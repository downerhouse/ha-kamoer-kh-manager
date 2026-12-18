import asyncio
import logging
from time import monotonic
from .connection_diagnostics import ConnectionDiagnostics
from datetime import timedelta
from bleak import BleakClient
from bleak_retry_connector import establish_connection
from homeassistant.components import bluetooth
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util
from homeassistant.helpers.storage import Store
from . import reagent
from .alerts import decode_status
from .protocol import REQUEST, LIVE_REQUEST, WRITE_UUID, NOTIFY_UUID, decode, decode_live, validated

_LOGGER=logging.getLogger(__name__)
from .polling import polling_options, MIN_ATTEMPT_SECONDS

class KamoerCoordinator(DataUpdateCoordinator):
    def __init__(self,hass,entry):
        self.entry = entry
        super().__init__(hass,_LOGGER,name=entry.title,config_entry=entry,update_interval=timedelta(minutes=polling_options(entry.options)["retry_interval"]))
        self.address=entry.data['address']
        self._lock=asyncio.Lock()
        self._accepted=None
        self._last_attempt = None
        self._manual_pending = False
        self._diagnostics=ConnectionDiagnostics(hass,self.address)
        self._store = Store(hass, 1, f"kamoer_kh.reagent.{entry.entry_id}")
        self._history = {}
        self._dirty = False

    async def async_load_history(self):
        try:
            saved = await self._store.async_load()
            if saved and reagent.valid_history(saved):
                self._history = saved
        except Exception:
            _LOGGER.warning("Could not load test reagent history", exc_info=True)

    async def _estimate(self, full, now):
        state, values = reagent.update(self._history, full, now)
        if state != self._history or self._dirty:
            self._history = state
            try:
                await self._store.async_save(state)
                self._dirty = False
            except Exception:
                if not self._dirty:
                    _LOGGER.warning("Could not save test reagent history", exc_info=True)
                self._dirty = True
        return values

    async def _read(self, packets):
        self._diagnostics.attempt()
        device=bluetooth.async_ble_device_from_address(self.hass,self.address,connectable=True)
        if device is None:
            raise RuntimeError('No connectable Bluetooth adapter sees device')
        client=None
        queue=asyncio.Queue()
        try:
            async with asyncio.timeout(55):
                started=monotonic()
                client=await establish_connection(BleakClient,device,self.address,max_attempts=1)
                self._diagnostics.connected(device,monotonic()-started)
                await client.start_notify(NOTIFY_UUID,lambda sender,data:queue.put_nowait(bytes(data)))
                await asyncio.sleep(2)
                async def request(command,parser,key):
                    await client.write_gatt_char(WRITE_UUID,command,response=True)
                    async with asyncio.timeout(15):
                        while True:
                            packet=await queue.get()
                            try:
                                status = decode_status(packet, command == LIVE_REQUEST)
                            except ValueError:
                                continue
                            # Keep this attempt separate from cached accepted measurements.
                            packets[key] = packet.hex()
                            packets[key + "_at"] = dt_util.utcnow()
                            packets.update(status)
                            # A sensor fault can itself cause unusable KH/pH.
                            # Keep its flags and still request the live packet.
                            try:
                                return parser(packet)
                            except ValueError:
                                return None
                full=await request(REQUEST,decode,'raw_full_packet')
                await asyncio.sleep(3)
                live=await request(LIVE_REQUEST,decode_live,'raw_live_packet')
                return full,live
        finally:
            if client is not None:
                try:
                    await asyncio.wait_for(client.disconnect(),10)
                except Exception:
                    _LOGGER.debug('Disconnect failed',exc_info=True)

    def _poll_diagnostics(self):
        return {'poll_interval':self.update_interval.total_seconds()/60,'next_retrieval':dt_util.now()+self.update_interval}

    async def async_manual_refresh(self):
        if self._manual_pending or self._lock.locked():
            return
        if self._last_attempt is not None and monotonic()-self._last_attempt < MIN_ATTEMPT_SECONDS:
            return
        self._manual_pending = True
        try:
            await self.async_refresh()
        finally:
            self._manual_pending = False

    async def _async_update_data(self):
        async with self._lock:
            if self._last_attempt is not None and monotonic()-self._last_attempt < MIN_ATTEMPT_SECONDS:
                return self.data
            options = polling_options(self.entry.options)
            self.update_interval=timedelta(minutes=options['retry_interval'])
            self._last_attempt = monotonic()
            now=dt_util.now()
            packets = {}
            try:
                full,live=await self._read(packets)
            except Exception as exc:
                self._diagnostics.failed_if_not_connected()
                _LOGGER.debug('Bluetooth read failed for %s: %s',self.address,exc)
                return {**(self._accepted or {}),**self._diagnostics.values,**self._poll_diagnostics(),**packets,'status':'unreachable','data_valid':False,'testing':None,'progress':None}
            if full is None or live is None:
                return {**(self._accepted or {}), **self._diagnostics.values,
                        **self._poll_diagnostics(), **packets, 'status': 'invalid',
                        'data_valid': False, 'testing': None, 'progress': None}
            # Device timestamps are assumed to use HA's configured local timezone.
            for key in ('last_test','next_test'):
                full[key]=full[key].replace(tzinfo=now.tzinfo)
            due=full['next_test']+timedelta(minutes=options['post_test_delay'])
            fresh=(now<due and full['last_test']<=now+timedelta(minutes=5))
            if self._accepted and full['last_test']<self._accepted['last_test']:
                fresh=False
            testing=live['stage']!=0 or 0<live['progress']<100
            good=validated(full,live) and fresh
            if good:
                estimates = await self._estimate(full, now)
                self._accepted={**full,**estimates,'kh':live['kh'],'ph':live['ph'],'last_validated':now}
                # Hourly ceiling catches manual tests and schedule changes.
                self.update_interval=max(timedelta(minutes=1),min(timedelta(minutes=options['normal_interval']),due-now))
            status='valid' if good else 'testing' if testing else 'awaiting_sync' if not validated(full,live) else 'stale'
            return {**(self._accepted or {}),**self._diagnostics.values,**self._poll_diagnostics(),**packets,'status':status,'data_valid':good,'testing':testing,'progress':live['progress'],'stage':live['stage']}
