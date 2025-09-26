import adi
import numpy as np

SAMPLE_RATE = 1e6  # Hz
CENTER_FREQ = 915e6  # Hz

RECIEVER_ADDR = "ip:192.168.3.1"
NUM_SAMPLES = 1000000  # number of samples returned per call to rx()


sdr_rx = adi.Pluto(RECIEVER_ADDR)  # or whatever your Pluto's IP is
sdr_rx.gain_control_mode_chan0 = "manual"
sdr_rx.rx_hardwaregain_chan0 = 20.0  # dB
sdr_rx.rx_lo = int(CENTER_FREQ)
sdr_rx.sample_rate = int(SAMPLE_RATE)
sdr_rx.rx_rf_bandwidth = int(
    SAMPLE_RATE
)  # filter width, just set it to the same as sample rate for now
sdr_rx.rx_buffer_size = NUM_SAMPLES


# Recieve samples
rx_samples = sdr_rx.rx()

# Normalize samples to (-1,1)
max_val = np.max(np.abs(rx_samples))
rx_samples /= max_val


# Convert to interleaved float array
interleaved_samples = np.empty(2 * rx_samples.size, dtype=np.float32)
interleaved_samples[0::2] = rx_samples.real
interleaved_samples[1::2] = rx_samples.imag

# Save to file (binary, same as GNU Radio File Sink)
interleaved_samples.tofile("data/custom.dat")


# Stop recieving
sdr_rx.rx_destroy_buffer()
