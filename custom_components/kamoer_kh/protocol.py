"""Read-only Kamoer KH protocol, based on observed BLE traffic."""
import struct
from datetime import datetime

REQUEST = bytes.fromhex('4d00000913000001000a000100')
LIVE_REQUEST = bytes.fromhex('4d00010814000000000a0039')
WRITE_UUID = '0000ff01-0000-1000-8000-00805f9b34fb'
NOTIFY_UUID = '0000ff02-0000-1000-8000-00805f9b34fb'

def f(data, offset):
    value = struct.unpack_from('>f', data, offset)[0]
    if not __import__('math').isfinite(value):
        raise ValueError('Non-finite value')
    return value

def stamp(data, offset):
    y,m,d,h,mi,s = data[offset:offset+6]
    return datetime(2000+y,m,d,h,mi,s)

def decode(data):
    if len(data)!=88 or data[:5]!=bytes.fromhex('4d04005413') or data[10:12]!=b'\x00\x01':
        raise ValueError('Unexpected full status packet')
    result = {key:f(data,offset) for key,offset in {'kh':15,'ph':19,'kh_upper':23,'kh_lower':27,'test_capacity':38,'test_remaining':42,'rise_capacity':46,'rise_remaining':50,'tank_volume':56,'seawater_used':60,'waste_capacity':65,'waste_used':69,'ph_lower':73,'ph_upper':77}.items()}
    result.update(last_test=stamp(data,31),next_test=stamp(data,81),mode={0:'manual',1:'automatic'}.get(data[14],'unknown'),full_testing=data[54],keep_kh={0:False,1:True}.get(data[55]),waste_monitoring={0:False,1:True}.get(data[64]))
    result['waste_percent']=100*result['waste_used']/result['waste_capacity'] if result['waste_capacity']>0 else None
    for prefix in ('test','rise'):
        capacity=result[prefix+'_capacity']
        result[prefix+'_percent']=100*result[prefix+'_remaining']/capacity if capacity>0 else None
    for key in ('tank_volume','seawater_used'):
        result[key]/=1000
    return result

def decode_live(data):
    if len(data)!=30 or data[:5]!=bytes.fromhex('4d04011a14') or data[10:12]!=b'\x00\x39':
        raise ValueError('Unexpected live status packet')
    return {'kh':f(data,14),'ph':f(data,18),'stage':data[27],'progress':data[28]}

def validated(full,live):
    return (full['full_testing']==0 and live['stage']==0 and live['progress'] in (0,100)
            and 0<=live['kh']<=30 and 0<=live['ph']<=14
            and full['kh']==live['kh'] and full['ph']==live['ph'])
