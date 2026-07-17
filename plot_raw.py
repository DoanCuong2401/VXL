import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from scipy.signal import butter
from scipy.signal import filtfilt
from scipy.signal import hilbert
from scipy.signal import find_peaks

FS = 8000

# ====================================
# LOAD CSV
# ====================================

df = pd.read_csv("inmp441_20260623_173033.csv")

signal = df["raw_24bit"].values.astype(float)

# ====================================
# BANDPASS 20-150Hz
# ====================================

b,a = butter(
    4,
    [20/(FS/2),150/(FS/2)],
    btype='band'
)

pcg = filtfilt(b,a,signal)

# ====================================
# HILBERT ENVELOPE
# ====================================

env = np.abs(hilbert(pcg))

# smooth 50ms

window = int(0.05*FS)

env = np.convolve(
    env,
    np.ones(window)/window,
    mode='same'
)

# ====================================
# PEAK DETECTION
# ====================================

peaks,_ = find_peaks(
    env,
    height=np.max(env)*0.25,
    distance=int(0.05*FS)
)

# ====================================
# PHÂN LOẠI S1-S2
# ====================================

S1 = []
S2 = []

for i in range(len(peaks)-1):

    dt = (peaks[i+1]-peaks[i])/FS

    if 0.05 < dt < 0.25:

        S1.append(peaks[i])
        S2.append(peaks[i+1])

# ====================================
# PLOT
# ====================================

t = np.arange(len(env))/FS

plt.figure(figsize=(16,8))

plt.plot(t,env,label="Envelope")

plt.scatter(
    np.array(S1)/FS,
    env[S1],
    color='red',
    s=40,
    label='S1'
)

plt.scatter(
    np.array(S2)/FS,
    env[S2],
    color='green',
    s=40,
    label='S2'
)

for s1,s2 in zip(S1,S2):

    plt.axvspan(
        s1/FS,
        s2/FS,
        alpha=0.15
    )

plt.legend()

plt.xlabel("Time (s)")
plt.ylabel("Envelope")

plt.title("Automatic S1-S2 Detection")

plt.show()

print("So cap S1-S2:",len(S1))