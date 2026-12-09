# Packet loss attribution in an indoor LoRaWAN deployment

Where every send attempt of a year-long indoor LoRaWAN deployment ended: no frame sent, lost on the radio links, stored through which gateway, kept by the data cleaning or not.

[![Dataset](https://img.shields.io/badge/dataset-Zenodo-1682D4?logo=zenodo&logoColor=white)](https://doi.org/10.5281/zenodo.15349730)
[![Data paper](https://img.shields.io/badge/data%20paper-IEEE%20Access-00629B?logo=ieee&logoColor=white)](https://doi.org/10.1109/ACCESS.2025.3569164)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-3DA639)](LICENSE)

Six end devices on one office floor at the University of Siegen sent a confirmed uplink about once a minute from 1 October 2024 to 30 September 2025. Each payload carries a counter of the device's send attempts; the LoRaWAN header carries the frame counter. The project gateway kerlink001 and community gateways of The Things Network received the uplinks. Comparing the two counters, and kerlink001's record with the record of every gateway, books each of the 3,145,617 send attempts to one stage ([`Results/03_ledger.csv`](Results/03_ledger.csv)):

| Stage | Attempts | Share (%) |
|---|---:|---:|
| No frame sent | 251,379 | 7.99 |
| Stored via kerlink001, kept by the cleaning | 2,660,268 | 84.57 |
| Stored via kerlink001, removed by the cleaning | 3,358 | 0.11 |
| Stored via community gateways only, kerlink001 silent | 1,304 | 0.04 |
| Stored via community gateways only, lost on the link to kerlink001 | 29,571 | 0.94 |
| Not stored, network silence | 199,442 | 6.34 |
| Not stored, kerlink001 silence | 7 | 0.00 |
| Not stored, lost on every link | 288 | 0.01 |

## Results

- **Delivery outside silences.** Of the frames transmitted outside the silences, 98.77 % are in kerlink001's cleaned file, 98.89 % reached kerlink001, and 99.989 % reached the database through some gateway ([`03_pdr_views.csv`](Results/03_pdr_views.csv)).
- **Silences.** Of the 199,737 frames that no gateway stored, 199,442 (99.85 %) fall into the 114 network silences, periods of at least 4 min in which nothing from any device reached the database (606 h in all). In 74 of kerlink001's 80 silences (589 of 628 h) no community gateway delivered anything either; in 2 (10.9 h) only kerlink001 was silent ([`02_record_views.csv`](Results/02_record_views.csv), [`03_kerlink001_silences.csv`](Results/03_kerlink001_silences.csv)).
- **The cleaned file's clock.** The cleaned file is timed by the database write, which follows the reception by a median of 27 ms but by up to 15 min around outages. In 4 outages, frames written late split a silence in two, so the cleaned file shows 84 interruptions where the same frames, timed by their reception, show 80 silences ([`03_cleaned_file_clock.csv`](Results/03_cleaned_file_clock.csv)).
- **Attempts without a frame.** Until 4 July 2025, while the devices stepped from SF12 down to SF7, 10.45 % of the attempts sent no frame; afterwards, stepping from SF7 up to SF10, 0.33 %. The fourth SF12 attempt and the second SF11 attempt of the 30-attempt cycle sent a frame 3 times each in those nine months. A duty cycle of 1 % per sub-band, with a frame held until a sub-band opens and an attempt refused while a frame is held, predicts exactly these two refusals and the spacing of the frames around them to within 0.18 s ([`04_by_schedule.csv`](Results/04_by_schedule.csv), [`04_timing.csv`](Results/04_timing.csv)).
- **CO<sub>2</sub>.** kerlink001's reception falls with the CO<sub>2</sub> a frame carries (odds ratio 0.943 per 100 ppm, 95 % interval 0.910 to 0.979), but not once the device, the local hour, the weekday and the SF are held fixed (0.977, 0.928 to 1.029). With these held fixed, the cleaned file still loses frames as CO<sub>2</sub> rises (0.857, 0.794 to 0.924), because the cleaning removes 0.37 % of the frames kerlink001 received in the highest CO<sub>2</sub> quintile against 0.04 % in the lowest ([`05_models.csv`](Results/05_models.csv), [`05_frames_by_quintile.csv`](Results/05_frames_by_quintile.csv)).

## Quick start

From the repository folder:

```bash
python3.12 -m venv .venv && source .venv/bin/activate && python -m pip install -r requirements.txt
python -m ipykernel install --user --name lorawan-loss-ledger --display-name "Python (LoRaWAN loss ledger)"
bash get_data.sh    # the three dataset files (5.6 GB) into ../all_data_files/, checked by MD5
bash run_all.sh     # the five notebooks in order, in place; about 5 min
```

The executed notebooks and the files in `Results/` hold the reported run, so the results can be read without running anything.

## Data

`get_data.sh` downloads three files of the [Zenodo record](https://doi.org/10.5281/zenodo.15349730) into `../all_data_files/`, beside the repository, and checks them; a file already there with the right checksum is kept.

| Local name | Zenodo file | Version | Size | MD5 | Holds |
|---|---|---|---:|---|---|
| `unsorted_combined_measurements_data.csv` | `1.unsorted_combined_measurements_data.csv` | [3](https://doi.org/10.5281/zenodo.23127026) | 2.86 GB | `fc595b7e2ec0fb66a17a9d7d27d77652` | every uplink, with the gateways that received it (up to four) |
| `combined_measurements_data.csv` | `1.combined_measurements_data.csv` | [4](https://doi.org/10.5281/zenodo.23496955) | 2.31 GB | `39869f0eaeaa3e815111659f751cdb07` | kerlink001's uplinks before the sensor cleaning |
| `cleaned_dataset_per_device.csv` | `3.cleaned_dataset_per_device.csv` | [4](https://doi.org/10.5281/zenodo.23496955) | 0.45 GB | `638d918ffc3a15bb10564c852df6e6b0` | kerlink001's uplinks after the sensor cleaning |

Notebook 01 writes the frame table, `Data_Files/frames.parquet`: one row per frame (device, session and frame counter), with the gateways that received it and whether the two kerlink001 files hold it. `Data_Files/` is not versioned.

## Notebooks

| Notebook | What it does | Results |
|---|---|---|
| [`01_Data_and_Counters`](01_Data_and_Counters.ipynb) | Frames of the raw export, sessions, gateways, the SF schedule, and the two published kerlink001 files against the frames | `01_*.csv` |
| [`02_Reconstruction_and_Silences`](02_Reconstruction_and_Silences.ipynb) | The packet-counter reconstruction on the cleaned file, rule for rule as first applied, and on three frame records; shared silences; thresholds from 2 to 60 min | `02_*.csv` |
| [`03_Loss_Ledger`](03_Loss_Ledger.ipynb) | Every attempt booked to one stage, delivery ratios on one denominator, each kerlink001 silence located, the cleaned file's clock | `03_*.csv` |
| [`04_Attempts_Without_Frame`](04_Attempts_Without_Frame.ipynb) | Attempts that sent no frame by schedule and month, their place in the SF cycle, the timing against the duty cycle | `04_*.csv` |
| [`05_CO2_and_Delivery`](05_CO2_and_Delivery.ipynb) | The cleaned file's CO<sub>2</sub> profiles, where their losses went, and kerlink001's reception against CO<sub>2</sub> with the device, hour, weekday and SF held fixed | `05_*.csv` |

[`loss_ledger.py`](loss_ledger.py) holds the shared code: the data files, the frame table, the reconstruction and the shared silences.

## Environment

Python 3.12 with the packages of [`requirements.txt`](requirements.txt), on the kernel `lorawan-loss-ledger` (see the quick start).

## Origin of the method

The packet-counter reconstruction is the method of Vincent Mwenda Mworia's Master's thesis, *Event-Conditioned Reliability Analysis of Indoor LoRaWAN Links Using Packet-Counter Reconstruction* (University of Siegen, 2026, [doi:10.5281/zenodo.24127720](https://doi.org/10.5281/zenodo.24127720)), and of the analysis code that goes with it, [vincentmworia/Master-Thesis-Reliability-Analysis-of-Indoor-LoRaWAN-Links-using-packet-counter-reconstruction](https://github.com/vincentmworia/Master-Thesis-Reliability-Analysis-of-Indoor-LoRaWAN-Links-using-packet-counter-reconstruction). This repository applies it rule for rule to the cleaned file and rebuilds it on frames, with the record of every gateway, the removals of the cleaning and the timing of the attempts.

## Citation

Cite the code with [`CITATION.cff`](CITATION.cff). For the measurements, cite the [dataset](https://doi.org/10.5281/zenodo.15349730) and the data paper: N. M. Obiri and K. Van Laerhoven, "A Comprehensive Data Description for LoRaWAN Path Loss Measurements in an Indoor Office Setting: Effects of Environmental Factors," *IEEE Access*, vol. 13, pp. 83148–83170, 2025, doi:10.1109/ACCESS.2025.3569164.

## License

The code is under the [MIT License](LICENSE). The dataset is published on Zenodo under CC BY 4.0.
