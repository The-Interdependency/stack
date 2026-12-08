"""Verify both boots, actual executing text, every process ordering and the disk output."""
from collections import Counter
import itertools
import json
from pathlib import Path
import re
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from composer import DIGEST, SPAN, read_disk, compose_image
from imagepack import inner

def verify(arch,base,initial,initrd,disk,log):
    text=log.read_text()
    events=[json.loads(line[8:]) for line in text.splitlines() if line.startswith('HARNESS {')]
    if [e['event'] for e in events]!=['boot','dispatch','isolation','rebuilt','reboot','boot','dispatch','isolation','completed']:
        raise ValueError('event sequence differs')
    boot,trial,isol,rebuild,reboot,nextboot,nexttrial,nextisol,done=events
    raw0=base.read_bytes();meta0=initial['meta']
    with disk.open('rb') as f: meta1,raw1=read_disk(f)
    def require(cond,label):
        if not cond: raise ValueError(label)
    require(meta0['arch']==arch==boot['arch']==nextboot['arch']==meta1['arch'],'architecture')
    require([boot['pid'],rebuild['pid'],nextboot['pid']]==[1,1,1],'in-guest PID 1')
    require(boot['cores'] == nextboot['cores'] == 1, 'single CPU')
    require(meta0['rule'] == boot['rule'] == initial['compiler']['rule'] == 'oldest', 'first rule')
    require(meta1['rule'] == nextboot['rule'] == rebuild['rule'] == 'newest', 'successor rule')
    require(raw1 == compose_image(raw0, meta0, bytes.fromhex(rebuild['native_bytes'])), 'only scheduler slot changed')
    require([meta0['generation'],meta1['generation']]==[0,1] and [boot['generation'],nextboot['generation']]==[0,1],'generations')
    require(boot['boot_id']==meta1['parent_boot_id']==done['birth']!=done['successor']==nextboot['boot_id'],'kernel boot IDs')
    require(DIGEST(raw0)==meta0['sha256']==boot['sha256']==rebuild['input_sha256'],'first image')
    require(DIGEST(raw1)==nextboot['sha256']==rebuild['output_sha256']==reboot['image'] and raw0!=raw1,'successor image')
    require(reboot['method']=='kexec' and meta0['initrd_sha256']==meta1['initrd_sha256']==DIGEST(initrd.read_bytes())==reboot['initramfs'],'same initramfs')
    require(meta0['core_sha256']==meta1['core_sha256']==rebuild['core'],'immutable base')
    actual=re.findall(r'UCHC active scheduler text ([0-9a-f]{64})',text)
    require(len(actual)==2 and actual[0]!=actual[1],'two distinct kernel text samples')
    perm=Counter({''.join(s):3 for s in itertools.permutations('ABC')})
    for meta,image,native,active,test in ((meta0,raw0,initial['compiler'],actual[0],trial),(meta1,raw1,rebuild,actual[1],nexttrial)):
        payload=inner(image,meta); offset=meta['offset']
        code=bytes.fromhex(native['native_bytes'])
        require(payload[offset:offset+SPAN]==code.ljust(SPAN,b'\xcc'),'native ELF code')
        require(payload[offset:offset+32].hex()==active,'running kernel text matches linked image')
        pairs=test['pairs']
        require(Counter(x for x,_ in pairs)==perm,'all six independent wake orders, three times each')
        require(all(y==(x if meta['generation']==0 else x[::-1]) for x,y in pairs),'observed task order')
    require(isol['observed']==nextisol['observed']=='child SIGSEGV, parent byte 0x51','private address spaces')
    return dict(arch=arch,first_sha256=DIGEST(raw0),successor_sha256=DIGEST(raw1),boot_ids=[boot['boot_id'],nextboot['boot_id']],
                first_donor=initial['compiler']['donor'],successor_donor=rebuild['donor'],trials_per_generation=len(trial['pairs']),
                examples=[{'wake':x,'before':y,'after':dict(nexttrial['pairs'])[x]} for x,y in trial['pairs'][:6]],
                boot_method='guest kexec in one QEMU process',running_text_hex=actual,initramfs_sha256=reboot['initramfs'],
                memory_isolation=[isol['observed'],nextisol['observed']])
