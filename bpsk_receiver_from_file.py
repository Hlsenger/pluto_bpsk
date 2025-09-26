import numpy as np
import matplotlib.pyplot as plt
import scipy.signal as signal

from sdr_utils import (
    root_raised_cosine_filter,
    load_signal_from_file,
    find_subsequence,
    BARKER_CODE,
)

# Exemple Parameters
plot_stage_graphs = True  # Plot graph of signal at every stage
signal_start = 60000  # Sample to start
signal_end = 70000  # Sample to end


# File Parameters(!Must be the same as the parameters used to generate the signal!)
fs = 1_000_000
num_samples = 20
samples_per_symbol = 8
num_frames = 10


def costas_loop(x, modulation="BPSK", loop_bandwidth=0.01, damping=0.707, Kp=None):
    n = len(x)
    y = np.zeros(n, dtype=complex)

    # Phase detector gain
    Kp = 1.0

    # Loop filter coefficients (2nd order)
    theta = loop_bandwidth / (damping + 0.25 / damping)
    d = 1 + 2 * damping * theta + theta**2
    K0 = 1.0  # NCO gain
    K1 = (4 * damping * theta) / (d * K0 * Kp)
    K2 = (4 * theta**2) / (d * K0 * Kp)

    phase = 0.0
    freq = 0.0
    phase_out = np.zeros(n)
    freq_out = np.zeros(n)

    for i in range(n):
        # Mix down with current estimate
        mixer = np.exp(-1j * phase)
        z = x[i] * mixer
        y[i] = z

        # Phase detector
        err = np.sign(np.real(z)) * np.imag(z)

        # Loop filter (second order)
        freq += K2 * err
        phase += freq + K1 * err

        phase_out[i] = phase
        freq_out[i] = freq

    return y, freq_out, phase_out


def coarse_frequency_estimator(signal_in, sample_rate, plot_results=False):
    signal_in = signal_in**2  # Squaring the BPSK signal removes the modulation

    # Compute spectrum
    spectrum = np.fft.fft(signal_in, len(signal_in))
    freqs = np.fft.fftfreq(len(signal_in), d=1 / sample_rate)

    # Find the frequency bin with maximum energy
    peak_index = np.argmax(np.abs(spectrum))
    cfo_hz = freqs[peak_index]

    spectrum_db = 20 * np.log10(np.abs(1 / len(signal_in) * spectrum))

    if plot_results:
        plt.plot(np.fft.fftshift(freqs), np.fft.fftshift(spectrum_db))
        plt.xlabel("Frequency (Hz)")
        plt.ylabel("Magnitude")
        plt.title("FFT Magnitude Spectrum")
        plt.show()

    return cfo_hz


# PLL with Mueller&Muller Timing error detection
def timing_estimator(samples, sps):
    mu = 0  # initial estimate of phase of sample
    out = np.zeros(len(samples) + 10, dtype=np.complex64)
    out_rail = np.zeros(
        len(samples) + 10, dtype=np.complex64
    )  # stores values, each iteration we need the previous 2 values plus current value
    i_in = 0  # input samples index
    i_out = 2  # output index (let first two outputs be 0)
    while i_out < len(samples) and i_in + 16 < len(samples):
        out[i_out] = samples[i_in]  # grab what we think is the "best" sample
        out_rail[i_out] = int(np.real(out[i_out]) > 0) + 1j * int(
            np.imag(out[i_out]) > 0
        )
        x = (out_rail[i_out] - out_rail[i_out - 2]) * np.conj(out[i_out - 1])
        y = (out[i_out] - out[i_out - 2]) * np.conj(out_rail[i_out - 1])
        mm_val = np.real(y - x)
        mu += sps + 0.3 * mm_val
        i_in += int(
            np.floor(mu)
        )  # round down to nearest int since we are using it as an index
        mu = mu - np.floor(mu)  # remove the integer part of mu
        i_out += 1  # increment output index

    samples_interpolated = signal.resample_poly(samples, 32, 1)
    out[i_out] = samples_interpolated[i_in * 32 + int(mu * 32)]
    return out


def main():
    # Instantiate root raised cosine filter
    rrc_h = root_raised_cosine_filter(101, 0.35, 8)

    # Upsampled baker code
    BARKER_CODE_upsampled = np.zeros(
        len(BARKER_CODE) * samples_per_symbol, dtype=np.complex64
    )
    BARKER_CODE_upsampled[::samples_per_symbol] = BARKER_CODE

    BARKER_CODE_filtered = signal.convolve(BARKER_CODE_upsampled, rrc_h, mode="same")

    # Load Signal from file
    file_signal = load_signal_from_file("data/test.dat")

    # Discard start of the signal to avoid having to deal with hardware Auto Gain Control transients
    file_signal = file_signal[signal_start:signal_end]

    # === Coarse carrier frequency offset estimation and correction
    frequency_offset = (
        coarse_frequency_estimator(file_signal, fs, plot_stage_graphs) / 2
    )
    print("Coarse frequency offset:", frequency_offset)

    # Create an correction oscillator to apply the frequency_offset
    t = np.arange(len(file_signal)) / fs
    correction_oscillator = np.exp(-1j * 2 * np.pi * frequency_offset * t)
    file_signal = file_signal * correction_oscillator

    ## === Barker cross-correlation to detect start of frame
    sig_corr = signal.correlate(file_signal, BARKER_CODE_filtered, mode="same")

    # Normalize correlation amplitude based on signal energy
    r2 = np.abs(file_signal) ** 2
    window = np.ones(len(BARKER_CODE_filtered))
    E_r = np.convolve(r2, window, mode="same")  # energy for each lag
    E_t = np.sum(np.abs(BARKER_CODE_filtered) ** 2)
    den = np.sqrt(E_r * E_t)
    sig_corr = sig_corr / den

    peaks, _ = signal.find_peaks(np.abs(sig_corr), height=0.9, distance=8)

    if plot_stage_graphs:
        plt.plot(np.abs(sig_corr))
        plt.scatter(peaks, np.abs(sig_corr)[peaks], color="red", zorder=2)
        plt.xlabel("Samples")
        plt.title("Maximum cross correlation absolute value")
        plt.show()

    # === Timing correction ===

    timing = file_signal[peaks[0] + 4 :: 8]
    # timing = timing_estimator(file_signal, 8)
    # timing = file_signal

    if plot_stage_graphs:
        plt.scatter(file_signal.real, file_signal.imag)
        plt.title("Scatter plot before timing correction")
        plt.show()

        plt.scatter(timing.real, timing.imag)
        plt.title("Scatter plot after timing correction")
        plt.show()

    # === Fine Frequency offset estimation and correction ===
    corrected, freq_est, phase_est = costas_loop(
        timing, modulation="BPSK", loop_bandwidth=0.3
    )

    if plot_stage_graphs:
        plt.scatter(corrected.real, corrected.imag, s=5, color="blue")
        plt.ylim(-1, 1)  # Y axis from -0.5 to 0.5
        plt.title("Scatter plot after fine frequency correction")
        plt.show()

    # === BPSK Demodulation ===
    bits = (corrected > 0).astype(int)

    # Convert barker to unipolar([0 1] instead of [-1 1] to compare with decoded bits)
    unipolar_barker = (BARKER_CODE + 1) / 2
    unipolar_barker = np.real(unipolar_barker).astype(int)

    # Ambiguity test
    frames1 = find_subsequence(bits, unipolar_barker)
    frames2 = find_subsequence(1 - bits, unipolar_barker)
    if len(frames2) > len(frames1):
        print("Flipped constellation detected")
        bits = 1 - bits
        frames = frames2
    else:
        frames = frames1

    current_frame = 0
    for i in range(len(frames) - 1):
        current_frame = i
        f1 = bits[frames[current_frame] + 13 : frames[current_frame + 1]]
        bytes_arr = f1.reshape(-1, 8)
        chars = "".join(chr(int("".join(map(str, b)), 2)) for b in bytes_arr)
        print(chars)


main()
