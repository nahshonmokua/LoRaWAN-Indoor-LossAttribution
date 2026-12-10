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
| Not stored, network silence | 198,974 | 6.33 |
| Not stored, kerlink001 silence | 316 | 0.01 |
| Not stored, lost on every link | 447 | 0.01 |

## Results

- **Delivery outside silences.** Of the frames transmitted outside the silences, 98.76 % are in kerlink001's cleaned file, 98.89 % reached kerlink001, and 99.972 % reached the database through some gateway. With silences of 2 to 60 min instead of 4 min, these ratios stay within 98.54 to 98.77 %, 98.67 to 98.89 % and 99.75 to 99.98 % ([`03_pdr_views.csv`](Results/03_pdr_views.csv), [`03_threshold_sensitivity.csv`](Results/03_threshold_sensitivity.csv)).
- **Silences.** Each of the 199,737 frames that no gateway stored is placed in time between the stored frames around it and booked by the silence that holds its time: 198,974 (99.62 %) to the 114 network silences, periods of at least 4 min in which nothing from any device reached the database (606 h in all), 316 to silences of kerlink001's record alone, and 447 to loss on every link. In 74 of kerlink001's 80 silences (589 of 628 h) no community gateway delivered anything either; in 2 (10.9 h) only kerlink001 was silent ([`02_record_views.csv`](Results/02_record_views.csv), [`03_kerlink001_silences.csv`](Results/03_kerlink001_silences.csv)).
- **Refusals during the silences.** A device whose uplink is not acknowledged transmits it again, and its modem refuses new attempts meanwhile. In the 6 silences of kerlink001's record during which community gateways stored frames (38.9 h), the modems refused 76.5 % of the attempts. In the network silences outside these, 96.9 % of the silent time, they refused 9.94 % of the attempts under the old schedule and 0.50 % under the new, against 10.12 % and 0.29 % in the day before and after, which indicates that the devices were acknowledged and the network server received the frames that the database lacks ([`06_silence_refusals.csv`](Results/06_silence_refusals.csv), [`06_summary.csv`](Results/06_summary.csv)).
- **The cleaned file's clock.** The cleaned file is timed by the database write, which follows the reception by a median of 27 ms but by up to 15 min around outages. In 4 outages, frames written late split a silence in two, so the cleaned file shows 84 interruptions where the same frames, timed by their reception, show 80 silences ([`03_cleaned_file_clock.csv`](Results/03_cleaned_file_clock.csv)).
- **Attempts without a frame.** Until 4 July 2025, while the devices stepped from SF12 down to SF7, 10.45 % of the attempts sent no frame; afterwards, stepping from SF7 up to SF10, 0.33 %. The fourth SF12 attempt and the second SF11 attempt of the 30-attempt cycle sent a frame 3 times each in those nine months. A duty cycle of 1 % per sub-band, with a frame held until a sub-band opens and an attempt refused while a frame is held, predicts exactly these two refusals and the spacing of the frames around them to within 0.18 s ([`04_by_schedule.csv`](Results/04_by_schedule.csv), [`04_timing.csv`](Results/04_timing.csv)).
- **The frames kerlink001 misses.** Outside kerlink001's silences, kerlink001 lacks 1.77 % of the frames of ED0 to ED4 that a community gateway received. It lacks 54.6 % of those that overlap the first-window acknowledgment of another device's uplink, placed at kerlink001 because the export does not record which gateway sent it, and 0.45 % of those that overlap neither an acknowledgment nor another device's uplink. Of the 29,554 frames it lacks, 72.2 % overlap one of these acknowledgments in either window and 4.6 % only another device's uplink. A frame whose first transmission no gateway receives is sent again 7 to 9 s later and stored late: 14,604 of the 2,103,980 frames at SF7 to SF10 with one attempt and one frame on either side, ED5 included. Their first transmissions, placed 6 to 12 s earlier, overlap such an acknowledgment in 57.7 % of cases, against 2.65 % for the frames stored on time. kerlink001's copies reach the network server a median 32 ms after reception and 0.045 % of them later than 0.2 s, so the server's 200 ms merging window loses almost none ([`06_overlap.csv`](Results/06_overlap.csv), [`06_late_frames.csv`](Results/06_late_frames.csv), [`06_latency.csv`](Results/06_latency.csv)).
- **Runs of attempts without a frame.** The modem transmits an unacknowledged confirmed uplink up to 8 times and refuses new attempts meanwhile. A model of this, with the duty cycle of the two sub-bands, predicts the length of the run that follows a frame at each position of the SF cycle. Of the 233,849 attempts without a frame between frames with consecutive frame counters, 97.4 % lie in runs it predicts. Until 4 July 2025, a run that only a full sequence of 8 transmissions explains follows 20.5 % of the frames received by community gateways only and 0.10 % of the frames kerlink001 received, counting the frames whose next frame counter arrived ([`06_runs_by_model.csv`](Results/06_runs_by_model.csv), [`06_runs_by_position.csv`](Results/06_runs_by_position.csv)).
- **The indoor environment.** Every frame carries five sensor readings: CO<sub>2</sub>, PM<sub>2.5</sub>, temperature, relative humidity and pressure. Logistic models give the odds ratio of delivery per interquartile range of each reading, with nothing else held fixed, with the device, the local hour, the weekday and the SF held fixed, and with the calendar month held fixed as well; the odds ratios below are those with all of these held fixed unless noted. Whether kerlink001 received a frame is asked of the 1,667,948 frames of ED0 to ED4 that a community gateway received, because a frame that kerlink001 missed is in the record only if a community gateway received it. Its reception is related to none of CO<sub>2</sub>, PM<sub>2.5</sub>, temperature and pressure in any of the models: the odds ratios lie between 0.96 and 1.04, and every 95 % interval includes 1. It rises with humidity (1.13, 1.03 to 1.26, without the month; 1.16, 0.99 to 1.34, with it): kerlink001 missed 1.53 % of these frames in the most humid fifth against 1.91 % in the driest. The cleaning, which screens the sensor readings for outliers, kept a frame that kerlink001 received less often at higher CO<sub>2</sub> (0.49, 0.42 to 0.58) and PM<sub>2.5</sub> (0.70, 0.62 to 0.79): it removed 0.37 % of the frames in the highest fifth of CO<sub>2</sub> against 0.04 % in the lowest, and 0.36 % against 0.01 % for PM<sub>2.5</sub>. The cleaned file therefore holds fewer frames at higher CO<sub>2</sub> (0.88, 0.81 to 0.97) and PM<sub>2.5</sub> (0.87, 0.81 to 0.94). Without the month held fixed, it also holds more frames at higher temperature (1.22, 1.10 to 1.36), which comes from the community gateways and not from the links: they received between 28 % and 95 % of the frames of ED0 to ED4 from month to month, and over the twelve months that share correlates at 0.87 with the share of all frames that kerlink001 did not receive, and at 0.10 with the share among the frames that a community gateway received ([`05_models.csv`](Results/05_models.csv), [`05_fifths.csv`](Results/05_fifths.csv), [`05_months.csv`](Results/05_months.csv)).

## Quick start

From the repository folder:

```bash
python3.12 -m venv .venv && source .venv/bin/activate && python -m pip install -r requirements.txt
python -m ipykernel install --user --name lorawan-loss-ledger --display-name "Python (LoRaWAN loss ledger)"
bash get_data.sh    # the three dataset files (5.6 GB) into ../all_data_files/, checked by MD5
bash run_all.sh     # the seven notebooks in order, in place; about 11 min
```

The executed notebooks and the files in `Results/` and `Figures/` hold the reported run, so the results can be read without running anything.

## Data

`get_data.sh` downloads three files of the [Zenodo record](https://doi.org/10.5281/zenodo.15349730) into `../all_data_files/`, beside the repository, and checks them; a file already there with the right checksum is kept.

| Local name | Zenodo file | Version | Size | MD5 | Holds |
|---|---|---|---:|---|---|
| `unsorted_combined_measurements_data.csv` | `1.unsorted_combined_measurements_data.csv` | [3](https://doi.org/10.5281/zenodo.23127026) | 2.86 GB | `fc595b7e2ec0fb66a17a9d7d27d77652` | every uplink, with the gateways that received it (up to four) |
| `combined_measurements_data.csv` | `1.combined_measurements_data.csv` | [4](https://doi.org/10.5281/zenodo.23496955) | 2.31 GB | `39869f0eaeaa3e815111659f751cdb07` | kerlink001's uplinks before the sensor cleaning |
| `cleaned_dataset_per_device.csv` | `3.cleaned_dataset_per_device.csv` | [4](https://doi.org/10.5281/zenodo.23496955) | 0.45 GB | `638d918ffc3a15bb10564c852df6e6b0` | kerlink001's uplinks after the sensor cleaning |

Notebook 01 writes the frame table, `Data_Files/frames.parquet`: one row per frame (device, session and frame counter), with the gateways that received it, the network server's time of its first copy, kerlink001's own clock at reception, its five sensor readings, and whether the two kerlink001 files hold it. `Data_Files/` is not versioned.

## Notebooks

| Notebook | What it does | Results |
|---|---|---|
| [`01_Data_and_Counters`](01_Data_and_Counters.ipynb) | Frames of the raw export, sessions, gateways, the SF schedule, and the two published kerlink001 files against the frames | `01_*.csv` |
| [`02_Reconstruction_and_Silences`](02_Reconstruction_and_Silences.ipynb) | The packet-counter reconstruction on the cleaned file, rule for rule as first applied, and with the same rule on three frame records; shared silences; thresholds from 2 to 60 min | `02_*.csv` |
| [`03_Loss_Ledger`](03_Loss_Ledger.ipynb) | Every attempt booked to one stage, each missing frame at its place in time; delivery ratios on one denominator, with thresholds from 2 to 60 min; each kerlink001 silence located; the cleaned file's clock | `03_*.csv` |
| [`04_Attempts_Without_Frame`](04_Attempts_Without_Frame.ipynb) | Attempts that sent no frame by schedule and month, their place in the SF cycle, the timing against the duty cycle | `04_*.csv` |
| [`05_Environment_and_Delivery`](05_Environment_and_Delivery.ipynb) | The five sensor readings against kerlink001's reception on the frames that a community gateway received, the cleaning, and the cleaned file: logistic models per interquartile range with the device, hour, weekday, SF and month held fixed, the five readings together, the highest against the lowest fifth, and the community gateways' reception by month | `05_*.csv` |
| [`06_Acknowledgments_and_Retransmissions`](06_Acknowledgments_and_Retransmissions.ipynb) | kerlink001's delay to the network server, the frames it misses against its own acknowledgments and the other devices' uplinks, frames stored late after a retransmission, the runs of attempts without a frame against a model of the modem firmware, and the modems' refusals during each silence of the network record | `06_*.csv` |
| [`07_Figures`](07_Figures.ipynb) | Three figures as vector PDFs at their printed width, with text of 8 pt or more: an example of a shared silence, the year by device and day (the attempts refused by the modem and the frames not stored), and the refused attempts by position in the SF cycle | `07_*.csv`, `Figures/*.pdf` |

[`loss_ledger.py`](loss_ledger.py) holds the shared code: the data files, the frame table, the reconstruction and the shared silences.

## Environment

Python 3.12 with the packages of [`requirements.txt`](requirements.txt), on the kernel `lorawan-loss-ledger` (see the quick start). Notebook 07 draws its text in Arial and Times New Roman and stops if matplotlib does not find them; on Ubuntu they come with the package `ttf-mscorefonts-installer`.

## Origin of the method

The packet-counter reconstruction is the method of Vincent Mwenda Mworia's Master's thesis, *Event-Conditioned Reliability Analysis of Indoor LoRaWAN Links Using Packet-Counter Reconstruction* (University of Siegen, 2026, [doi:10.5281/zenodo.24127720](https://doi.org/10.5281/zenodo.24127720)), and of the analysis code that goes with it, [vincentmworia/Master-Thesis-Reliability-Analysis-of-Indoor-LoRaWAN-Links-using-packet-counter-reconstruction](https://github.com/vincentmworia/Master-Thesis-Reliability-Analysis-of-Indoor-LoRaWAN-Links-using-packet-counter-reconstruction). This repository applies it rule for rule to the cleaned file and rebuilds it on frames, with the record of every gateway, the removals of the cleaning and the timing of the attempts.

## Citation

Cite the code with [`CITATION.cff`](CITATION.cff). For the measurements, cite the [dataset](https://doi.org/10.5281/zenodo.15349730) and the data paper: N. M. Obiri and K. Van Laerhoven, "A Comprehensive Data Description for LoRaWAN Path Loss Measurements in an Indoor Office Setting: Effects of Environmental Factors," *IEEE Access*, vol. 13, pp. 83148–83170, 2025, doi:10.1109/ACCESS.2025.3569164.

## License

The code is under the [MIT License](LICENSE). The dataset is published on Zenodo under CC BY 4.0.
