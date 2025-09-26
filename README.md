 # BPSK Transmitter & Receiver with ADALM-Pluto in Python


 This repository contains a **minimal working implementation** of a **Binary Phase Shift Keying (BPSK)** transmitter and receiver using the **ADALM-Pluto SDR** and Python. It is intended as an educational starting point for experimenting with digital modulation and software-defined radio.

## 📡 System Overview

![System diagram](./images/diagram.png)

### Transmitter blocks

The transmitter is the simple part of the system, it takes an array of bits and modulates them into a filtered BPSK signal.

* Data - Array of bites to be transmited
* Frame Builder - Build data block by appending a 13 bit [Barker code](https://en.wikipedia.org/wiki/Barker_code) and zero padding each symbol with the desired sample per symbol(8 by default)
* Modulation - Modulate the data block, currenly only supports BPSK modulation
* Root Raised Cosine Filter - Apply a [root raised cosine filter](https://en.wikipedia.org/wiki/Root-raised-cosine_filter) to reduce the signal bandwidth and inter symbolic interference.

### Receiver blocks

The receiver  is the complex part of the system, where it has to deal with frame start detection, carrier frequency offset in frequency and phase and sampling timing errors before demodulating the transmitted signal. Bellow is given an brief description of the function of each block in the diagram

#### Root Raised Cosine Filter -
Apply a matched [root raised cosine filter](https://en.wikipedia.org/wiki/Root-raised-cosine_filter) to maximize signal to noise ratio
#### Frame  Detector - 
Detect the start of a frame by doing a cross correlation between the received signal and a known Barker code
#### Coarse Frequency Sync - 
Estimate  and compensate the coarse offset in frequency between transmitter and receiver. It is done via an FFT on the squared received signal. Since the BPSK signal that is modulated is always -1 and 1, squaring the received modulated signal leaves us with a pure carrier signal twice of the frequency. By taking the frequency of the peak in the FFT of the squared signal, we can estimate the frequency offset between the transmitter and receiver. And then multiply the received signal by the complex exponential of the estimated frequency offset to correct for it.

#### Timing Sync

It estimates and corrects the symbol-timing offset between the transmitter and receiver. Because the receiver’s sampling clock is rarely perfectly aligned with the transmitter’s, symbols may be sampled at incorrect instants, causing inter-symbol interference and degraded detection. This code implements a simpler approach by using the known position of the Barker preamble to estimate the symbol start position and then applying an offset so that the sampling point is as close as possible to the optimal instant.

#### Fine Frequency Sync -

Estimates and compensate the fractional frequency offset and phase offset between transmited and recieved signals. It is implemented using a  [Costas Loop](https://en.wikipedia.org/wiki/Costas_loop), that is basically a PLL where in the case of the BPSK the error function simply return the angle between the received symbol and the constellation real axis, since both symbols of BPSK are usually aligned as pure real symbols.

####  Demodulation - 
After all the processing the constellation is clear enough to be decoded, in the case of BPSK, the demodulation is trivial as data = (symbol.real) > 0.
#### Preamble Detector -

After the demodulation, we search the known preamble(Barker code) on the received signal
so the frames can be properly processed. 


## 🚀 How to Run


### Running without the ADALM-Plutos

This code can be run without the ADALM-Pluto hardware. You only need Python 3 with the `numpy` and `scipy` packages installed.

```bash
python bpsk_receiver_from_file.py
```

This script should produce the graphs of every step of the demodulation of  previously saved signal and show the output on the console.


### Running with ADALM-Plutos

If you have the appropriate hardware, you can run the other files in this repository

### Transmitting your own message 

The script  pluto_tx.py  can be used to transmit your own messages. Before transmitting ,editing the variables at the start of the file to set the desired message, pluto address, center frequency, etc.

### Recieving your own message

Whike pluto_tx.py is running, you can run pluto_rx_to_file.py to recieved the transmission and save to a raw binary file. It might be nescessary to change pluto address and output file name before running


## 📂 Repository Structure

* bpsk_reciever_from_file.py - BPSK receiver implementation that uses a binary file from a previously recorded transmission, does not require SDR hardware
* sdr_utils.py - SDR utility functions used by the transmitter and receiver
* pluto_tx.py - BPSK transmitter implementation, **requires the ADALM-Pluto SDR**
* pluto_rx_to_file.py - BPSK receiver that records a raw transmission to file, **requires the ADALM-Pluto SDR**
* data folder - Contain previously captured raw samples using the ADALM-Pluto SDR to be used with the bpsk_reciever_from_file.py file without the need of the radio hardware.
* README.md - This file
