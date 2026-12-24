# Circuit Lab

Solve linear DC resistor networks with independent voltage and current sources. Inspect node voltages, component currents, signed power, Kirchhoff current residuals and power balance. Sweep component values to explore sensitivity without wiring physical hardware.

## Run

Python 3.10 or newer.

```sh
python -m pip install -r requirements.txt
python circuit_lab.py examples/divider.json
python circuit_lab.py examples/divider.json --sweep R2 --values 100 500 1000 2000 5000
python -m unittest discover -s tests -v
```

Netlist JSON contains a `components` array. Each component has a unique name, type (`R`, `V`, `I`), positive and negative terminal names (`p`, `n`), and a value in ohms, volts or amperes. Ground is node `0`. Current is positive from p to n, and positive power denotes absorption. A positive current source sends current from p to n.

![Computed voltage-divider sweep](docs/divider.svg)

[Input](examples/divider.json) · [Sweep output](examples/sweep.json) · [Method and limits](docs/method.md)

## Computed analysis walkthrough

![Animated computed example](docs/analysis.gif)

The solver now separates source-delivered power, source-absorbed power, resistor dissipation and the signed accounting residual (watts). The animation sweeps R2 over 50 calculated operating points, displaying output voltage and total dissipation.

[MP4 video](docs/analysis.mp4) | [Full-resolution result](docs/analysis.png)

Reproduce the media with Pillow and FFmpeg installed (and the solver dependencies):

    python tools/render_demo.py

## Verification

Tests compare 200 seeded voltage dividers with closed-form solutions, and cover current sources, floating voltage sources, negative voltage, parallel branches, singular circuits, invalid inputs and sweeps. Each solve independently checks KCL, source voltage constraints and signed power balance. Singular and excessively ill-conditioned systems are rejected.

This is a linear, ideal, steady-state educational and research solver, not SPICE or electrical safety certification. No AC, transient, semiconductor, thermal, tolerance or physical layout model is included. Do not use the output alone to design or operate hazardous electrical systems.

MIT licensed. [Security](SECURITY.md)
