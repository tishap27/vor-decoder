import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import signal

from gen_synthetic import write_iq
from vor_decode import load_iq, decode, FS

BEARINGS = [0, 45, 90, 135, 180, 270, 359]
SNR = 20
TMP = "plot_tmp.iq"
NOTE = f"Simulated signal, SNR {SNR} dB"
os.makedirs("images", exist_ok=True)


def signed_err(dec, true):
    return (dec - true + 180) % 360 - 180


def front_end(iq):
    # same steps as decode(), returns the 30 Hz variable (am) and reference (ref) signals
    am = np.abs(iq)
    am = am / am.mean() - 1
    am = signal.decimate(am, 5, ftype="fir", zero_phase=True)
    am = signal.decimate(am, 4, ftype="fir", zero_phase=True)
    sos = signal.butter(4, [9960 - 1000, 9960 + 1000], btype="bandpass", fs=FS, output="sos")
    sub = signal.sosfiltfilt(sos, am)
    ph = np.unwrap(np.angle(signal.hilbert(sub)))
    inf = np.diff(ph) * FS / (2 * np.pi)
    inf = np.append(inf, inf[-1])
    return am, inf - inf.mean()


# run decoder on all test bearings 
decoded = []
for b in BEARINGS:
    write_iq(TMP, b, seconds=5, snr_db=SNR)
    _, mean, _ = decode(load_iq(TMP))
    decoded.append(mean)
errs = [signed_err(d, b) for d, b in zip(decoded, BEARINGS)]

#  graph : the two 30 Hz tones 
demo_b = 90
write_iq(TMP, demo_b, seconds=5, snr_db=SNR)
iq = load_iq(TMP)
_, demo_mean, _ = decode(iq)
am, ref = front_end(iq)
sos30 = signal.butter(2, [25, 35], btype="bandpass", fs=FS, output="sos")
var30 = signal.sosfiltfilt(sos30, am)
ref30 = signal.sosfiltfilt(sos30, ref)
s = slice(int(1.0 * FS), int(1.1 * FS))
t = (np.arange(s.stop - s.start) / FS) * 1000
fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(t, ref30[s] / np.abs(ref30[s]).max(), label="Reference 30 Hz (FM subcarrier)")
ax.plot(t, var30[s] / np.abs(var30[s]).max(), label="Variable 30 Hz (AM)")
ax.set_xlabel("Time (ms)")
ax.set_ylabel("Normalised amplitude")
ax.set_title(f"VOR 30 Hz tones: true {demo_b}°, decoded {demo_mean:.1f}°\n{NOTE}")
ax.legend(loc="upper right")
ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig("images/vor_tones.png", dpi=200)
plt.close(fig)

# graph : true vs decoded 
fig, ax = plt.subplots(figsize=(5.5, 5.5))
ax.plot([0, 360], [0, 360], "--", color="gray", label="Ideal")
ax.plot(BEARINGS, decoded, "o", label="Decoded")
ax.set_xlabel("True bearing (°)")
ax.set_ylabel("Decoded bearing (°)")
ax.set_title(f"True vs decoded bearing\n{NOTE}")
ax.legend()
ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig("images/vor_true_vs_decoded.png", dpi=200)
plt.close(fig)

# graph : error per bearing 
fig, ax = plt.subplots(figsize=(8, 4))
bars = ax.bar([str(b) for b in BEARINGS], errs)
for bar, e in zip(bars, errs):
    ax.annotate(f"{e:+.2f}", (bar.get_x() + bar.get_width() / 2, e),
                ha="center", va="bottom" if e >= 0 else "top", fontsize=9)
ax.axhline(0, color="black", linewidth=0.8)
ax.set_xlabel("True bearing (°)")
ax.set_ylabel("Error (°)")
ax.set_title(f"Decoding error per bearing (max {max(abs(e) for e in errs):.2f}°)\n{NOTE}")
ax.grid(alpha=0.3, axis="y")
fig.tight_layout()
fig.savefig("images/vor_error.png", dpi=200)
plt.close(fig)

os.remove(TMP)
print("bearing  decoded  error")
for b, d, e in zip(BEARINGS, decoded, errs):
    print(f"{b:7d}  {d:7.2f}  {e:+.2f}")
print(f"\nMAX ABS ERROR: {max(abs(e) for e in errs):.2f} deg")