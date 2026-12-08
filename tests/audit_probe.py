"""Throwaway adversarial probe for the voice layer (audit pass)."""
import os, sys, struct, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'chhk'))
import envelope as E

OK, BAD = 'PASS', 'BUG '

def show(name, cond, detail=''):
    print(f'{OK if cond else BAD} {name} {detail}')

# 1. codec mismatch within one session (should be rejected, is it?)
p0 = E.build_voice(b'\x11'*8, E.CODEC_OPUS_16K, 0, 2, 8, b'aaaa')
p1 = E.build_voice(b'\x11'*8, E.CODEC_MULAW_8K, 1, 2, 8, b'bbbb')
asm = E.VoiceAssembler()
asm.add(p0)
try:
    asm.add(p1)
    show('mixed-codec session rejected', False, f'-> accepted, reassembled={asm.reassemble()!r}')
except ValueError as e:
    show('mixed-codec session rejected', True, f'({e})')

# 2. session hijack: different sender, same session id, fills a gap
sid = b'\x33'*8
attacker_chunk = E.build_voice(sid, E.CODEC_OPUS_16K, 1, 2, 8, b'EVIL')
legit = E.build_voice(sid, E.CODEC_OPUS_16K, 0, 2, 8, b'good')
asm2 = E.VoiceAssembler(sid)
asm2.add(legit)
try:
    asm2.add(attacker_chunk, sender_key_id='attacker') if 'sender_key_id' in E.VoiceAssembler.add.__code__.co_varnames else asm2.add(attacker_chunk)
    show('cross-sender chunk rejected', False, f'-> accepted, reassembled={asm2.reassemble()!r}')
except (ValueError, TypeError) as e:
    show('cross-sender chunk rejected', True, f'({e})')

# 3. nack index 255 (never a legal chunk index)
try:
    body = E.build_voice_nack(sid, [255], chunk_total=200)
    show('nack rejects impossible index 255', False, f'-> {body!r}')
except ValueError:
    show('nack rejects impossible index 255', True)

# 4. u16 boundaries
for n, expect in [(65535, True), (65536, False)]:
    try:
        E.chunk_voice(b'\x00'*n)
        show(f'chunk_voice({n}) accepted', expect)
    except ValueError:
        show(f'chunk_voice({n}) accepted', not expect)

# 5. total_bytes lying (assembler must refuse)
pp = [E.build_voice(b'\x44'*8, 1, i, 2, 9, (b'aaaa' if i == 0 else b'bbbb')) for i in (0, 1)]
a3 = E.VoiceAssembler()
for x in pp: a3.add(x)
try:
    a3.reassemble(); show('lying total_bytes refused', False)
except ValueError as e:
    show('lying total_bytes refused', True, f'({e})')

# 6. single huge frame > MTU accepted?
big = E.build_voice(b'\x55'*8, 1, 0, 1, 65535, b'\x00'*65535)
show('single 64KiB frame size', len(big) < 65536, f'payload={len(big)}')
d = E.parse_voice(big)
show('single 64KiB frame parses', d['frame_len'] == 65535)
