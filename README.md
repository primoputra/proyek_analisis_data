# Bike Sharing Dashboard

Dibutuhkan Python 3.11.

## Setup Enviroment - Anaconda
```
conda create --name main-ds python=3.11
conda activate main-ds
pip install -r requirements.txt
```

## Setup  Environment - Shell/Terminal
```
mkdir proyek_analisis_data
cd proyek_analisis_data
pipenv install
pipenv shell
pip install -r requirements.txt
```

## Run Steamlit app
```
streamlit run dashboard/dashboard.py
```

## Menjalankan Tes
```
pip install pytest
pytest
```

## Struktur Folder
```
proyek_analisis_data/
├── .streamlit/
│   └── config.toml         # Tema dashboard
├── dashboard/
│   ├── dashboard.py        # Tampilan dashboard Streamlit
│   ├── olah_data.py        # Pengolahan data dashboard
│   ├── gaya.css            # Gaya kartu dan panel
│   └── main_data.csv       # Data bersih per jam
├── data/
│   ├── day.csv             # Dataset harian
│   ├── hour.csv            # Dataset per jam
│   └── Readme.txt          # Keterangan dataset
├── tests/
│   ├── test_dashboard.py
│   └── test_olah_data.py
├── notebook.ipynb          # Notebook analisis lengkap
├── requirements.txt        # Daftar dependency
├── README.md               # Dokumentasi proyek
└── url.txt                 # Link dashboard
```

## Penulis
- **Nama:** Primo Putra Ramadhan
- **Dataset:** Bike Sharing Dataset (Kaggle)
