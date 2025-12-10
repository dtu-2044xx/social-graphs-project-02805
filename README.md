# Content

```
.
├── utilities/          Contains the all of the external code used by the explainer notebook
│   ├── *.py
├── data.db             Our SQLite3 database containing all of the raw data used by our analysis functions
├── Data_Set_S1.txt     The LabMT wordlist used for sentiment analysis. Retrieved from https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0026752
├── environment.yml     Conda environment file for recreating our Python virtual environment
├── explainer.ipynb     Our explainer notebook
├── README.md           This file
├── report.pdf          Our report
```

# Conda Python virtual environment setup

## Create

`conda env create -f environment.yml`

## Activate

`conda activate 02805-env`

## Update

`conda env update -f environment.yml --prune`
