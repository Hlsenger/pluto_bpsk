import numpy as np
import adi
import scipy.signal as signal

from sdr_utils import root_raised_cosine_filter, string_to_bits, BARKER_CODE


SAMPLE_RATE = 1e6  # Hz
CENTER_FREQ = 915e6  # Hz
TRANSMISSION_MSG = "Test Message"


TRANSMITTER_ADDR = "ip:192.168.2.1"
TRANSMITTER_GAIN = -10
RECIEVER_ADDR = "ip:192.168.3.1"


def build_frame(message_str, sps):
    data_bits = string_to_bits(message_str)

    # Put bits as -1 and 1(BPSK)
    bitstream = 2 * data_bits - 1

    # Add barker code
    bitstream = np.concatenate((BARKER_CODE, bitstream))

    bitstream_padded = np.zeros(len(bitstream) * sps)
    bitstream_padded[::sps] = bitstream

    rrc_h = root_raised_cosine_filter(101, 0.35, sps)
    bitstream_padded = signal.convolve(bitstream_padded, rrc_h, mode="same")

    bitstream_padded *= 2**14

    bitstream_padded = bitstream_padded.astype(np.complex64)

    return bitstream_padded


sdr = adi.Pluto(TRANSMITTER_ADDR)
sdr.sample_rate = int(SAMPLE_RATE)
sdr.tx_rf_bandwidth = int(
    SAMPLE_RATE
)  # filter cutoff, just set it to the same as sample rate
sdr.tx_lo = int(CENTER_FREQ)
sdr.tx_hardwaregain_chan0 = int(TRANSMITTER_GAIN)  # TX Power, -90 to 0 dB


frame_buffers = [build_frame(f"{TRANSMISSION_MSG} #{i:03}", 8) for i in range(1, 100)]

# Build a big Tx buffer with many frames to guarantee they are sent in a single transmission
tx_buffer = np.concatenate(frame_buffers)


print("Transmission started...")
for i in range(100):
    sdr.tx(tx_buffer)  # transmit the batch of samples once

print("Tranmission done!")

sdr.tx_destroy_buffer()
