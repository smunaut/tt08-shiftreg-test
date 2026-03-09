#!/usr/bin/env python3

import random
import rp2
import time

from ttboard.boot.demoboard_detect import DemoboardDetect
from ttboard.demoboard import DemoBoard

import gc
gc.threshold(10000)

DemoboardDetect.probe()

tt = DemoBoard()


# Select project
tt.shuttle.tt_um_shiftreg_test.enable()

# Switch CPU clock to 200 MHz
machine.freq(200_000_000)

# Set the clock pin to high manually
tt.clk.high()
tt.clk.mode = tt.clk.OUT

# Class to use PIO to shift data
class PIOShift:

	def __init__(self, sm_id=0, freq=10_000_000):

		# Program
		@rp2.asm_pio(
			out_init = tuple(rp2.PIO.OUT_LOW for i in range(4)),
			set_init = (rp2.PIO.OUT_HIGH,),
			out_shiftdir = rp2.PIO.SHIFT_RIGHT,
			autopull = True, pull_thresh = 4,
			autopush = True, push_thresh = 4
		)
		def exec_shift_prog():
			# Set output value
			out(pins, 4)

			# Toggle clock
			set(pins, 0)
			set(pins, 1)

			# Read the block containing all input pins
			in_(pins, 4)

		# State machine
		self.sm = rp2.StateMachine(
			sm_id,
			exec_shift_prog,
			freq = freq,
			in_base  = tt.pins.pin_uo_out4,
			out_base = tt.pins.pin_ui_in4,
			set_base = tt.pins.clk.raw_pin,
		)

		self.sm.active(1)

	def shift(self, data_out):
		self.sm.put(data_out)
		return self.sm.get() ^ 0xf

# Generate an array of random numbers
data = [random.randint(0,15) for i in range(128)]

# Create PIO access
pio = PIOShift(freq=100_000_000)

# Loop indefinitely
err = 0
idx = 0

while True:
	# Shift value
	rv = pio.shift(data[idx & 127])

	# If we're enough shifted, check result
	if idx >= 36:
		ref = data[(idx - 36) & 127]
		if rv != ref:
			err += 1

	# Display status periodically
	if (idx % 1000) == 0:
		print("Shifted %6d nibbles, %3d errors" % (idx, err,))

	# Increment index
	idx += 1

