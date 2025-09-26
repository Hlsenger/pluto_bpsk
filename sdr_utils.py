import numpy as np


#13 bits barker code
BARKER_CODE = np.array([+1, +1, +1, +1, +1, -1, -1, +1, +1, -1, +1, -1, +1],dtype=complex)

def root_raised_cosine_filter(num_taps, beta, sps):
    """
    Generate a Root Raised Cosine (RRC) filter.

    Args:
        num_taps : int
            The number of taps (coefficients) of the filter. Determines the filter length.
        beta : float
            Roll-off factor of the filter. Must be in the range [0, 1].
            Controls the excess bandwidth: 0 = minimum bandwidth, 1 = maximum bandwidth.
        sps : int
            Samples per symbol. Determines the oversampling factor.

    Returns:
        np.array containing the impulse response of the RRC filter.
    """
    Ts = sps
    t = np.arange(num_taps) - (num_taps-1)//2
    h = np.sinc(t/Ts) * np.cos(np.pi*beta*t/Ts) / (1 - (2*beta*t/Ts)**2)

    return h


def string_to_bits(s):
    return np.array([int(bit) for char in s for bit in f"{ord(char):08b}"],dtype=np.int32)



def find_subsequence(arr, seq):
    n = len(seq)
    indices = [i for i in range(len(arr) - n + 1) if np.array_equal(arr[i:i+n], seq)]
    return np.array(indices)


def load_signal_from_file(file_path):
    with open(file_path, 'rb') as file:
        data = np.fromfile(file, dtype=np.complex64)
    return data
