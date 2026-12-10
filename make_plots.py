import os

from gen_synthetic import write_iq
from vor_decode import load_iq, decode

BEARINGS = [0, 45, 90, 135, 180, 270, 359]
SNR = 20
TMP = "plot_tmp.iq"


def signed_err(dec, true):
    return (dec - true + 180) % 360 - 180


# run decoder on all test bearings 
decoded = []
for b in BEARINGS:
    write_iq(TMP, b, seconds=5, snr_db=SNR)
    _, mean, _ = decode(load_iq(TMP))
    decoded.append(mean)
errs = [signed_err(d, b) for d, b in zip(decoded, BEARINGS)]

os.remove(TMP)
print("bearing  decoded  error")
for b, d, e in zip(BEARINGS, decoded, errs):
    print(f"{b:7d}  {d:7.2f}  {e:+.2f}")
print(f"\nMAX ABS ERROR: {max(abs(e) for e in errs):.2f} deg")