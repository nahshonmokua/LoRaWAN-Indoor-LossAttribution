#!/bin/bash
# Downloads the three dataset files from Zenodo into ../all_data_files/, beside this repository, and checks their checksums.
# A file that is already there with the right checksum is kept.
set -e
cd "$(dirname "$0")"
mkdir -p ../all_data_files
get() {  # Zenodo record, file name on Zenodo, local name, MD5
    local path="../all_data_files/$3"
    if [ -f "$path" ] && printf '%s  %s\n' "$4" "$path" | md5sum --check --status; then
        echo "$path: present, checksum correct"
    else
        curl -L "https://zenodo.org/api/records/$1/files/$2/content" -o "$path"
        printf '%s  %s\n' "$4" "$path" | md5sum --check
    fi
}
get 23127026 1.unsorted_combined_measurements_data.csv unsorted_combined_measurements_data.csv fc595b7e2ec0fb66a17a9d7d27d77652
get 23496955 1.combined_measurements_data.csv combined_measurements_data.csv 39869f0eaeaa3e815111659f751cdb07
get 23496955 3.cleaned_dataset_per_device.csv cleaned_dataset_per_device.csv 638d918ffc3a15bb10564c852df6e6b0
