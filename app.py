import io
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
import xml.etree.ElementTree as ET
import math
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.dates import YearLocator, DateFormatter

st.set_page_config(page_title="Marchfeld Data Dashboard", layout="wide")

STATIONS = ["M10", "M9"]

@st.cache_data
def read_excel(path, **kwargs):
    return pd.read_excel(io.BytesIO(path), **kwargs)

def generate_chart(fruchtfolge_file_path, start_year, end_year, options, station):
    pflanzenhoehe_file_path = fruchtfolge_file_path
    show_temperature = options['temperature']
    show_bodenbearbeitung = options['bodenbearbeitung']
    show_duenger = options['duenger']
    show_pflanzenhoehe = options['pflanzenhoehe']
    show_chlorid = options['chlorid']
    show_bromid = options['bromid']
    show_beregnung = options['beregnung']
    show_fruchtfolge = options['fruchtfolge']
    show_nitrat_saugkerze = options['nitrat_saugkerze']
    show_nitrat_sickerwanne = options['nitrat_sickerwanne']
    show_klimadaten = options['klimadaten']
    show_sickerwassermenge = options['sickerwassermenge']
    show_n_frachten = options['n_frachten']
    selected_parameters = options["nmin"]
    # Read the data
    nmin_df = read_excel(fruchtfolge_file_path, sheet_name=f"Nmin_{station}")
    fruchtfolge_df = read_excel(fruchtfolge_file_path, sheet_name=f"Bew_{station}")
    df_bodenbearbeitung = read_excel(fruchtfolge_file_path, sheet_name=f"Bew_{station}")
    df_pflanzenhoehe = read_excel(pflanzenhoehe_file_path, sheet_name="Protokoll", header=None)
    df_pflanzenhoehe = df_pflanzenhoehe[[1, 7]]
    df_pflanzenhoehe.columns = ['Date', 'Plant height']
    df_pflanzenhoehe['Date'] = pd.to_datetime(df_pflanzenhoehe['Date'], format='%d.%m.%Y', errors='coerce', dayfirst=True)
    df_pflanzenhoehe['Plant height'] = pd.to_numeric(df_pflanzenhoehe['Plant height'], errors='coerce')

    # Read irrigation data
    df_beregnung = read_excel(fruchtfolge_file_path, sheet_name=f"Bew_{station}", usecols=['Unnamed: 17', 'Unnamed: 18'])
    df_beregnung.columns = ['Date', 'Rain amount mm']
    df_beregnung['Rain amount mm'] = pd.to_numeric(df_beregnung['Rain amount mm'], errors='coerce')
    df_beregnung['Date'] = pd.to_datetime(df_beregnung['Date'], format='%d.%m.%Y', errors='coerce', dayfirst=True)

    # Read fertilizer data
    df_duenger = read_excel(fruchtfolge_file_path, sheet_name=f"Bew_{station}")
    df_duenger = df_duenger.rename(columns={'Unnamed: 11': 'Date', 'Unnamed: 13': 'kg N/ha'})
    df_duenger['Date'] = pd.to_datetime(df_duenger['Date'], format='%d.%m.%Y', errors='coerce', dayfirst=True)
    df_duenger = df_duenger[df_duenger['Date'].notna()]
    df_duenger['kg N/ha'] = pd.to_numeric(df_duenger['kg N/ha'].astype(str).str.replace(',', '.'), errors='coerce')
    df_duenger = df_duenger[(df_duenger['Date'].dt.year >= start_year) & (df_duenger['Date'].dt.year <= end_year)]

    # Read climate data from the "Klimadaten_Spartacus" sheet in the Excel file
    spartacus_file_path = fruchtfolge_file_path  # Ensure this points to the actual path of the Spartacus file
    df_klimadaten = read_excel(spartacus_file_path, sheet_name='Klimadaten_Spartacus', usecols=['time', 'RR [kg m-2]', 'TX [degree_Celsius]'])

    # Rename columns for better clarity
    df_klimadaten.columns = ['Date', 'Precipitation', 'Temperature']

    # Convert the 'Date' column from string format to datetime
    df_klimadaten['Date'] = pd.to_datetime(df_klimadaten['Date'].astype(str).str[:10], format='%Y-%m-%d')

    # Entfernen Sie Zeilen mit NaN in der Temperaturspalte, um durchgehende Linien zu vermeiden
    df_klimadaten = df_klimadaten.dropna(subset=['Temperature'])

    # Stellen Sie sicher, dass die Daten nach Datum sortiert sind
    df_klimadaten = df_klimadaten.sort_values(by='Date')

    # Filter the data between the start and end dates
    df_klimadaten = df_klimadaten[
        (df_klimadaten['Date'].dt.year >= start_year) & (df_klimadaten['Date'].dt.year <= end_year)]

    # Read seepage water data
    df_sickerwasser = read_excel(pflanzenhoehe_file_path, sheet_name="Protokoll", usecols=[1, 10])
    df_sickerwasser.columns = ['Date', 'Seepage water amount']
    df_sickerwasser['Seepage water amount'] = pd.to_numeric(df_sickerwasser['Seepage water amount'], errors='coerce')
    df_sickerwasser = df_sickerwasser.dropna(subset=['Seepage water amount'])
    df_sickerwasser['Date'] = pd.to_datetime(df_sickerwasser['Date'], format='%d.%m.%Y', errors='coerce', dayfirst=True)
    df_sickerwasser = df_sickerwasser[
        (df_sickerwasser['Date'].dt.year >= start_year) & (df_sickerwasser['Date'].dt.year <= end_year)]

    # Read N-loads data
    df_n_frachten = read_excel(pflanzenhoehe_file_path, sheet_name="Protokoll", skiprows=4)
    if df_n_frachten.shape[1] <= 25:
        st.warning("Protokoll: column Z (N loads) is missing. N loads are omitted.")
        df_n_frachten = pd.DataFrame(columns=['Date', 'N-loads'])
    else:
        df_n_frachten = df_n_frachten.iloc[:, [1, 25]].copy()
    df_n_frachten.columns = ['Date', 'N-loads']
    df_n_frachten['N-loads'] = pd.to_numeric(df_n_frachten['N-loads'], errors='coerce')
    df_n_frachten = df_n_frachten.dropna(subset=['N-loads'])
    df_n_frachten['Date'] = pd.to_datetime(df_n_frachten['Date'], format='%d.%m.%Y', errors='coerce', dayfirst=True)
    df_n_frachten = df_n_frachten[
        (df_n_frachten['Date'].dt.year >= start_year) & (df_n_frachten['Date'].dt.year <= end_year)]

    # Renaming columns
    fruchtfolge_df = fruchtfolge_df.rename(
        columns={'Unnamed: 2': 'Crop', 'Unnamed: 4': 'Start', 'Unnamed: 5': 'End'})
    fruchtfolge_df['Start'] = pd.to_datetime(fruchtfolge_df['Start'], format='%d.%m.%Y', errors='coerce')
    fruchtfolge_df['End'] = pd.to_datetime(fruchtfolge_df['End'], format='%d.%m.%Y', errors='coerce')
    fruchtfolge_df['Crop_ID'] = fruchtfolge_df['Crop'].astype('category').cat.codes

    df_bodenbearbeitung = df_bodenbearbeitung.rename(
        columns={'Unnamed: 14': 'Type', 'Unnamed: 15': 'Date', 'Unnamed: 16': 'Depth'})
    df_bodenbearbeitung['Date'] = pd.to_datetime(df_bodenbearbeitung['Date'], format='%d.%m.%Y', errors='coerce')
    df_bodenbearbeitung['Depth'] = pd.to_numeric(df_bodenbearbeitung['Depth'], errors='coerce')

    # Apply filtering based on the selected date range
    df_pflanzenhoehe = df_pflanzenhoehe[
        (df_pflanzenhoehe['Date'].dt.year >= start_year) & (df_pflanzenhoehe['Date'].dt.year <= end_year)]
    fruchtfolge_df = fruchtfolge_df[
        (fruchtfolge_df['Start'] <= pd.Timestamp(f'{end_year}-12-31')) & (fruchtfolge_df['End'] >= pd.Timestamp(f'{start_year}-01-01')) & (fruchtfolge_df['End'] >= fruchtfolge_df['Start']) & fruchtfolge_df['Crop'].notna()]
    df_bodenbearbeitung = df_bodenbearbeitung[
        (df_bodenbearbeitung['Date'].dt.year >= start_year) & (df_bodenbearbeitung['Date'].dt.year <= end_year)]
    df_beregnung = df_beregnung[
        (df_beregnung['Date'].dt.year >= start_year) & (df_beregnung['Date'].dt.year <= end_year)]

    # Convert relevant columns to numeric values
    nmin_df[['Unnamed: 21', 'Unnamed: 22', 'Unnamed: 23']] = nmin_df[
        ['Unnamed: 21', 'Unnamed: 22', 'Unnamed: 23']].apply(pd.to_numeric, errors='coerce')

    # Select relevant columns and rename
    nmin_data = nmin_df[['Unnamed: 2', 'Unnamed: 21', 'Unnamed: 22', 'Unnamed: 23']].copy()
    nmin_data.columns = ['Date', '0-30 cm', '30-60 cm', '60-90 cm']
    nmin_data['Date'] = pd.to_datetime(nmin_data['Date'], format='%d.%m.%Y', errors='coerce', dayfirst=True)
    nmin_data = nmin_data.dropna().sort_values('Date')

    mask = (nmin_data['Date'].dt.year >= start_year) & (nmin_data['Date'].dt.year <= end_year)
    nmin_data = nmin_data[mask]

    fig, ax = plt.subplots(4, 1, figsize=(12, 20), sharex=True)
    cax = None

    # Finde das minimale und maximale Datum über alle relevanten Datensätze hinweg
    min_date = pd.Timestamp(f'{start_year}-01-01')
    max_date = pd.Timestamp(f'{end_year}-12-31')

    # First diagram with temperature data
    if show_temperature:
        ax[0].plot(df_klimadaten['Date'], df_klimadaten['Temperature'], color='red', linewidth=0.5, alpha=0.5)
        ax[0].set_ylabel('Temperature (°C)', color='red', fontsize=16)
        ax[0].grid(True, axis='y')  # Add grid lines for y-axis

    # Add secondary y-axis for rainfall and irrigation
    ax0_secondary = ax[0].twinx()
    ax0_secondary.set_ylabel('Precipitation / Irrigation (light green) in mm', color='blue', fontsize=13)
    ax0_secondary.invert_yaxis()  # Invert the secondary y-axis
    if show_beregnung:
        ax0_secondary.bar(df_beregnung['Date'], df_beregnung['Rain amount mm'], width=7, color='aquamarine', alpha=0.95)
    if show_klimadaten:
        ax0_secondary.bar(df_klimadaten['Date'], df_klimadaten['Precipitation'], width=2, color='blue', alpha=0.5)
    ax0_secondary.tick_params(axis='y', labelcolor='blue', labelsize=14)

    # Configure the x-axis with larger font for year labels
    if show_temperature:
        ax[0].set_title(f'{station} - Temperature, Precipitation and Irrigation', fontsize=20)
    ax[0].set_xlim(pd.to_datetime(f'{start_year}-01-01'), pd.to_datetime(f'{end_year}-12-31'))
    ax[0].xaxis.set_major_locator(YearLocator())
    ax[0].xaxis.set_major_formatter(DateFormatter('%Y'))  # Show only years

    # Apply consistent font size for x-axis labels to match the fourth diagram
    ax[0].tick_params(axis='x', which='major', labelsize=16)  # Use the same labelsize as the fourth diagram
    ax[0].tick_params(axis='y', which='major', labelsize=14)  # Set desired font size for y-axis tick labels


    # 2.diagramm Setze die y-Achse explizit, um eine feste obere Grenze zu definieren
    # Setze die y-Achse explizit, um eine feste obere Grenze zu definieren
    ax[1].set_ylim(0, 160)  # Begrenze die y-Achse auf 0 bis 160

    if show_pflanzenhoehe:
        # Plot plant height as an area
        ax[1].fill_between(
            df_pflanzenhoehe['Date'].to_numpy(),
            0,
            df_pflanzenhoehe['Plant height'].to_numpy(dtype=float),
            where=(df_pflanzenhoehe['Plant height'] > 0),
            interpolate=True,
            color='darkgreen',
            alpha=0.5,
            zorder=2  # Ebene für Pflanzendaten
        )
        ax[1].plot(
            df_pflanzenhoehe['Date'],
            df_pflanzenhoehe['Plant height'],
            marker='o',
            linestyle='-',
            color='darkgreen',
            linewidth=0.5,
            markersize=1.5,
            zorder=2
        )

    if show_bodenbearbeitung:
        for index, row in df_bodenbearbeitung.iterrows():
            if not pd.isna(row['Date']):
                # Draw only the vertical line at each "Bodenbearbeitung" date
                ax[1].axvline(x=row['Date'], color='orange', linestyle='-', linewidth=1, zorder=1)

    # Add a custom legend for Bodenbearbeitung with larger font size
    if show_bodenbearbeitung:
        ax[1].legend(
        [plt.Line2D([0], [0], color='orange', linestyle='-', linewidth=1)],
        ['Soil Tillage'],
        loc='lower left',
        frameon=True,
        fontsize=14
    )

    # Zeichne die Düngemittel-Balken auf der sekundären Achse mit einem niedrigeren zorder
    if show_duenger:
        ax_duenger = ax[1].twinx()  # Sekundäre Achse erstellen
        ax_duenger.invert_yaxis()  # Y-Achse invertieren
        ax_duenger.set_ylim(80, 0)  # Setze die Grenzen von 80 bis 0
        ax_duenger.set_ylabel('Fertilization in kg N ha$^{-1}$', color='saddlebrown', fontsize=14)
        ax_duenger.grid(False)

        bar_width = 15
        # Düngemittel-Balken mit niedrigem Zorder zeichnen
        ax_duenger.bar(
            df_duenger['Date'],
            df_duenger['kg N/ha'],
            width=bar_width,
            color='saddlebrown',
            hatch='/',
            alpha=0.5,
            zorder=3  # Niedrigster zorder für Düngemittel-Balken
        )

    if show_fruchtfolge:
        # Obergrenze der y-Achse für die Positionen verwenden
        upper_limit = ax[1].get_ylim()[1]

        # Position der Fruchtfolge-Beschriftung knapp unterhalb der oberen Begrenzung
        label_y_position = upper_limit - 8  # 8 Einheiten unter der oberen Begrenzung für die Beschriftung
        bar_y_position = upper_limit - 16  # 15 Einheiten unter der oberen Begrenzung für die Balken

        # Zeichne die grünen Balken knapp unterhalb der Fruchtfolge-Beschriftung
        for index, row in fruchtfolge_df.iterrows():
            bar_width = (row['End'] - row['Start']).days
            ax[1].barh(
                y=bar_y_position,
                width=bar_width,
                left=row['Start'],
                height=3,
                color='darkgreen',
                alpha=0.5,
                zorder=1  # Setzt die grünen Balken auf eine niedrigere Ebene
            )

    # Zeichne die Fruchtfolge-Beschriftungen zuletzt, um sie oben anzuzeigen
    if show_fruchtfolge:
        for index, row in fruchtfolge_df.iterrows():
            bar_width = (row['End'] - row['Start']).days

            # Erzeuge eine sichtbare Beschriftung mit deckendem Hintergrund
            ax[1].text(
                max(row['Start'], min_date) + (min(row['End'], max_date) - max(row['Start'], min_date)) / 2,
                label_y_position,
                row['Crop'],
                ha='center',
                va='center',
                color='black',  # Dunklere Schrift für besseren Kontrast
                fontsize=14,
                fontweight='bold',
                bbox=dict(facecolor='white', alpha=1, edgecolor='black', linewidth=1.5, boxstyle='round,pad=0.3'),
                zorder=7  # Höchste Ebene, über allem
            )

    # Position der sekundären Achse rechts einstellen
    if show_duenger:
        ax_duenger.yaxis.set_label_position("right")
        ax_duenger.yaxis.tick_right()

        ax_duenger.spines["right"].set_color('saddlebrown')
        ax_duenger.spines["right"].set_linewidth(2)
        ax_duenger.tick_params(axis='y', colors='saddlebrown', labelsize=14)

    if show_fruchtfolge or show_pflanzenhoehe or show_bodenbearbeitung or show_duenger:
        ax[1].set_title(f'{station} - Crop Rotation, Soil Tillage and Plant Height', fontsize=20)
        ax[1].set_ylabel('Plant Height (cm)', fontsize=18)
        ax[1].grid(True, axis='y')  # Add grid lines for y-axis
        ax[1].tick_params(axis='y', labelsize=14)

    # Set x-axis limits to remove extra space at the edges
    ax[1].set_xlim(min_date, max_date)

    # Zeichne vertikale Linien bei jedem Jahr für bessere Übersicht
    for year in range(start_year, end_year + 1):
        ax[1].axvline(pd.to_datetime(f'{year}-01-01'), color='gray', linestyle='--', linewidth=0.5, zorder=1)

    # New third diagram for Nmin as contour plots
    if selected_parameters and nmin_data['Date'].nunique() >= 2:
        depths = ['0-30 cm', '30-60 cm', '60-90 cm']
        titles = ['0-30 cm', '30-60 cm', '60-90 cm']

        # Define a custom colormap that ranges from white to dark red
        colors = ['white', '#783f04']
        cmap = LinearSegmentedColormap.from_list('white_to_brown', colors, N=45)
        # Set the color scale to range from 0 to 100
        global_min = 0
        global_max = 220 # Set to 100 for the color bar range

        # Adjust the color levels for the color bar
        levels = np.linspace(global_min, global_max, 15)

        fig.subplots_adjust(left=0.2)  # Adjust left margin to make space for the colorbar

        # Remove the independent x-axis for the third plot
        for i, depth in enumerate(depths):
            dates = nmin_data['Date']
            values = pd.to_numeric(nmin_data[depth], errors='coerce')

            # Create 2D grid with repeated values for contour plotting
            X, Y = np.meshgrid(dates, [i, i + 1])  # Use the same X (dates) as the other plots
            Z = np.vstack([values, values])

            # Create the contour plot using the custom colormap and adjusted levels
            contour = ax[2].contourf(X, Y, Z, levels=levels, cmap=cmap, vmin=global_min, vmax=global_max)
            ax[2].text(dates.min(), i + 0.5, titles[i], va='center', ha='right', fontsize=14, color='black',
                       rotation=90)

        ax[2].set_yticks([])  # Hide Y-axis ticks
        ax[2].set_title(f'{station} - Plant-available Nitrogen (N$_{{\\mathrm{{min}}}}$)',  fontsize=20)
        ax[2].grid(True)

        ax[2].set_ylim(len(depths), 0)  # Invert the y-axis to show 0-30 cm at the top
        # Remove the x-label for now as it will be shared with the other plots

        # Add color bar on the right side of the third plot
        cax = fig.add_axes(
            [0.92, ax[2].get_position().y0, 0.02, ax[2].get_position().height])  # Adjust position for right side
        cbar = fig.colorbar(contour, cax=cax, orientation='vertical')

        # Set color bar ticks and increase tick label font size
        cbar.set_ticks(range(0, 221, 20))  # Display ticks from 0 to 220 at intervals of 20
        cbar.ax.tick_params(labelsize=16)  # Increase font size of tick labels

        # Set the color bar label
        cbar.set_label('Nmin (kg N ha$^{-1}$)', rotation=90, labelpad=15, fontsize=16)  # Adjust as needed

        # Set x-axis limits to remove extra space at the edges
        ax[2].set_xlim(min_date, max_date)

    # Fourth diagram for NO3, Chloride, Bromide, Precipitation, Seepage Water, and N-loads
    df_no3 = read_excel(fruchtfolge_file_path, sheet_name='SW_NO3')
    date_column_no3 = df_no3.columns[0]
    df_no3[date_column_no3] = pd.to_datetime(df_no3[date_column_no3], format='%d.%m.%Y', errors='coerce', dayfirst=True)

    nitrat_column = 'Unnamed: 2'
    sickerwanne_column = 'Unnamed: 3'  # New column for Nitrat Sickerwanne
    chlorid_column = 'Unnamed: 8'
    bromid_column = 'Unnamed: 15'  # New column for Bromid

    def extract_numeric(value):
        try:
            return float(value.strip().replace(',', '.'))
        except ValueError:
            return None

    df_no3[nitrat_column] = df_no3[nitrat_column].apply(lambda x: extract_numeric(str(x)))
    df_no3[sickerwanne_column] = df_no3[sickerwanne_column].apply(
        lambda x: extract_numeric(str(x)))  # Apply extraction to Sickerwanne column
    df_no3[chlorid_column] = df_no3[chlorid_column].apply(lambda x: extract_numeric(str(x)))
    df_no3[bromid_column] = df_no3[bromid_column].apply(
        lambda x: extract_numeric(str(x)))  # Apply extraction to Bromid column
    df_no3 = df_no3[df_no3[date_column_no3].notna()]
    df_no3 = df_no3[(df_no3[date_column_no3].dt.year >= start_year) & (df_no3[date_column_no3].dt.year <= end_year)]

    ax3 = ax[3].twinx()  # Create a secondary y-axis for the fourth diagram

    # Dynamische Festlegung des oberen Y-Werts, falls max_y_value zu niedrig ist
    max_y_value = max(20, int(np.ceil(max([0] + df_sickerwasser['Seepage water amount'].dropna().tolist() + df_n_frachten['N-loads'].dropna().tolist()) / 5) * 5))  # Mindestens auf 20 setzen, falls max_y_value zu klein ist
    ax3.set_ylim(0, max_y_value)
    ax3.set_yticks(range(0, max_y_value + 1, 5))  # Setzt Y-Ticks im Abstand von 5

    if show_nitrat_saugkerze and nitrat_column in df_no3.columns:
        # Plotting Nitrat Suction Lysimeter values
        ax[3].plot(df_no3[date_column_no3], df_no3[nitrat_column], label='Nitrate Suction Cup 150 cm', linestyle='--', color='orangered', linewidth=0.5)
        ax[3].scatter(df_no3[date_column_no3], df_no3[nitrat_column], color='orangered', s=4)

    if show_nitrat_sickerwanne and sickerwanne_column in df_no3.columns:
        # Plotting Nitrate Seepage Pan values
        ax[3].plot(df_no3[date_column_no3], df_no3[sickerwanne_column], label='Nitrate Lysimeter 150 cm', linestyle='--', color='orange', linewidth=0.5)
        ax[3].scatter(df_no3[date_column_no3], df_no3[sickerwanne_column], color='orange', s=4)

    if show_chlorid and chlorid_column in df_no3.columns:
        # Plotting Chloride values
        ax[3].plot(df_no3[date_column_no3], df_no3[chlorid_column], label='Chloride Suction Cup 150 cm', linestyle='--',
                   color='silver', linewidth=0.5)
        ax[3].scatter(df_no3[date_column_no3], df_no3[chlorid_column], color='silver', s=4)

    if show_bromid and bromid_column in df_no3.columns:
        # Plotting Bromide values
        ax[3].plot(df_no3[date_column_no3], df_no3[bromid_column], label='Bromide Lysimeter 150 cm', linestyle='--',
                   color='black', linewidth=0.5)
        ax[3].scatter(df_no3[date_column_no3], df_no3[bromid_column], color='black', s=4)

    if show_nitrat_saugkerze or show_nitrat_sickerwanne or show_chlorid or show_bromid:
        # Horizontal line at 50 mg/l for nitrate drinking water limit
        ax[3].axhline(y=50, color='crimson', linestyle='--')
        ax[3].text(pd.Timestamp(f'{end_year}-12-31'), 24, 'Nitrate threshold for drinking water 50 mg l $^{-1}$', color='crimson', ha='right',
                   va='bottom', fontsize=14)

        ax[3].set_title(f'{station} - Nitrate in Seepage Water and N loads',
                        fontsize=20)
        ax[3].set_xlabel('')
        ax[3].set_ylabel('Concentration (mg l$^{-1}$)', fontsize=16)
        ax[3].tick_params(axis='y', labelsize=14)  # Ändern Sie labelsize auf die gewünschte Schriftgröße, z.B. 14, 16 etc.
        ax[3].set_ylim(0, 300)  # Begrenze die y-Achse auf 0 bis 300 mg/L
        ax[3].grid(True)

    if show_sickerwassermenge and not df_sickerwasser.empty:
        sickerwasser_bars = ax3.bar(df_sickerwasser['Date'], df_sickerwasser['Seepage water amount'], width=5,
                                    color='royalblue', alpha=0.7, label='seepage water')

        # Plot N-loads bars on the secondary y-axis
    if show_n_frachten and not df_n_frachten.empty:
        n_frachten_bars = ax3.bar(df_n_frachten['Date'], df_n_frachten['N-loads'], width=20, color='brown',
                                  alpha=0.5, label='N loads biannual')



    # Add legend for Seepage Water and N-loads
    handles, labels = ax[3].get_legend_handles_labels()
    if show_sickerwassermenge and not df_sickerwasser.empty and not any("Seepage water amount" in label for label in labels):
        handles.append(sickerwasser_bars[0])
        labels.append('Seepage water amount')
    if show_n_frachten and not df_n_frachten.empty and not any("N loads biannual" in label for label in labels):
        handles.append(n_frachten_bars[0])
        labels.append('N loads biannual')
    ax[3].legend(handles, labels, loc='upper right', fontsize=14)

    # Adjust y-axis tick label font size
    ax3.tick_params(axis='y', labelsize=14)

    # First diagram
    ax[3].tick_params(axis='x', labelsize=18)  # Adjust the size (e.g., 14) as needed for the first diagram

    # Synchronisieren der x-Achsen-Ticks, um sicherzustellen, dass Jahresangaben auch im vierten Diagramm erscheinen
    ax[3].set_xlim(pd.to_datetime(f'{start_year}-01-01'), pd.to_datetime(f'{end_year}-12-31'))
    ax[3].xaxis.set_major_locator(YearLocator())
    ax[3].xaxis.set_major_formatter(DateFormatter('%Y'))

    # Label for the secondary y-axis in the fourth diagram
    ax3.set_ylabel('Seepage water (mm) / N loads (kg ha$^{-1}$)', color='teal', fontsize=13)

    # Set x-axis limits to remove extra space at the edges
    ax[2].set_xlim(min_date, max_date)


    # Assign stable SVG IDs exclusively to movable graphical elements.
    for i, axis in enumerate(fig.axes):
        if axis is cax:
            axis.set_gid("move-colorbar")
            continue
        if axis.title.get_text():
            axis.title.set_gid(f"move-title-{i}")
        for j, label in enumerate([axis.xaxis.label, axis.yaxis.label]):
            if label.get_text():
                label.set_gid(f"move-axis-label-{i}-{j}")
        for j, label in enumerate(axis.texts):
            if label.get_text():
                label.set_gid(f"move-text-{i}-{j}")
        legend = axis.get_legend()
        if legend is not None:
            legend.set_gid(f"move-legend-{i}")
    return fig


def editor_html(fig, start, end, station):
    """Self-contained SVG editor; all dragging and export run in the browser."""
    buf = io.StringIO()
    with matplotlib.rc_context({"svg.fonttype": "path"}):
        fig.savefig(buf, format="svg", bbox_inches="tight", pad_inches=.18)
    raw = buf.getvalue()
    svg = raw[raw.index("<svg"):raw.rindex("</svg>")+6]
    template = r"""<!doctype html>
<html><head><meta charset="utf-8"><style>
* { box-sizing:border-box; }
body { margin:0; font:14px system-ui,sans-serif; color:#222; background:#fff; }
#toolbar { display:flex; flex-wrap:wrap; align-items:center; gap:8px; padding:10px; position:sticky; top:0; background:#fff; border-bottom:1px solid #ddd; z-index:2; }
button,select { font:inherit; border:1px solid #bbb; padding:7px 12px; border-radius:6px; background:white; color:#222; cursor:pointer; }
button.primary { background:#1673b1; color:white; border-color:#1673b1; }
#status { font-size:12px; color:#555; }
#viewport { overflow:auto; background:#f2f4f6; padding:12px; }
#paper { background:#fff; margin:auto; width:100%; line-height:0; }
#paper svg { display:block; width:100%; height:auto; touch-action:pan-y; }
#paper .drag-target { cursor:grab; touch-action:none; }
#paper .drag-target.active { cursor:grabbing; }
#paper .drag-target.selected { filter:drop-shadow(0 0 1.6px #2684ff); }
#paper .drag-target:hover { filter:drop-shadow(0 0 1px #2684ff); }
</style></head><body>
<div id="toolbar">
<button id="undo">Undo</button><button id="reset">Reset all</button>
<button id="smaller" disabled>−</button><label>Object size <input id="size" type="number" min="25" max="200" step="5" value="100" disabled style="width:65px"> %</label><button id="larger" disabled>+</button><button id="reset-size" disabled>100%</button>
<label>View <select id="zoom"><option value="75">75%</option><option value="100" selected>100%</option><option value="125">125%</option><option value="150">150%</option></select></label>
<label>Export <select id="dpi"><option>150</option><option selected>300</option><option>600</option></select> dpi</label>
<button class="primary" id="png">Download PNG</button><button id="svg">Download SVG</button>
<span id="status">Click an object to resize or drag it. Data are locked.</span>
</div><div id="viewport"><div id="paper">__SVG__</div></div>
<script>
(() => {
const root=document.querySelector('#paper svg'), status=document.querySelector('#status');
const ns='http://www.w3.org/2000/svg', paper=document.querySelector('#paper');
const groups=Array.from(root.querySelectorAll('g[id^="move-"]'));
const offsets=new Map(), history=[];
let drag=null, selected=null;
const centers=new Map();
const sizeInput=document.querySelector('#size');
function select(g){
  if(selected)selected.classList.remove('selected');
  selected=g;
  if(g)g.classList.add('selected');
  for(const id of ['size','smaller','larger','reset-size']) document.getElementById(id).disabled=!g;
  sizeInput.value=g?Math.round(offsets.get(g)[2]*100):100;
}
function resize(percent){
  if(!selected)return;
  const old=offsets.get(selected).slice(), n=Math.max(25,Math.min(200,Number(percent)||100));
  if(n/100!==old[2]){
    history.push([selected,...old]);
    apply(selected,old[0],old[1],n/100);
  }
  sizeInput.value=n;
  status.textContent='Object size: '+n+'%.';
}
sizeInput.addEventListener('change',()=>resize(sizeInput.value));
document.querySelector('#smaller').onclick=()=>resize(Math.round(offsets.get(selected)[2]*100)-5);
document.querySelector('#larger').onclick=()=>resize(Math.round(offsets.get(selected)[2]*100)+5);
document.querySelector('#reset-size').onclick=()=>resize(100);
function apply(g,x,y,scale=1) {
  offsets.set(g,[x,y,scale]);
  const [cx,cy]=centers.get(g);
  g.setAttribute('transform','translate('+x+' '+y+')'+(g.dataset.originalTransform?' '+g.dataset.originalTransform:'')+' translate('+cx+' '+cy+') scale('+scale+') translate('+(-cx)+' '+(-cy)+')');
}
for(const g of groups){
  g.dataset.originalTransform=g.getAttribute('transform')||'';
  g.classList.add('drag-target');
  offsets.set(g,[0,0,1]);
  // Transparent hit rectangle enables grabbing whitespace inside a legend or label.
  const box=g.getBBox(), hit=document.createElementNS(ns,'rect');
  centers.set(g,[box.x+box.width/2,box.y+box.height/2]);
  hit.setAttribute('x',box.x-3);hit.setAttribute('y',box.y-3);
  hit.setAttribute('width',Math.max(1,box.width+6));hit.setAttribute('height',Math.max(1,box.height+6));
  hit.setAttribute('fill','transparent');hit.setAttribute('data-editor-hit','1');
  g.insertBefore(hit,g.firstChild);
}
function point(e,g){
  const ctm=g.parentNode.getScreenCTM();
  return new DOMPoint(e.clientX,e.clientY).matrixTransform(ctm.inverse());
}
root.addEventListener('pointerdown',e=>{
  const g=e.target.closest('g[id^="move-"]');
  if(e.button!==0)return;
  if(!g){select(null);return;}
  select(g);
  e.preventDefault();
  const p=point(e,g), old=offsets.get(g).slice();
  drag={g,p,old,id:e.pointerId};
  g.classList.add('active');
  root.setPointerCapture(e.pointerId);
});
root.addEventListener('pointermove',e=>{
  if(!drag||drag.id!==e.pointerId)return;
  const p=point(e,drag.g);
  apply(drag.g,drag.old[0]+p.x-drag.p.x,drag.old[1]+p.y-drag.p.y,drag.old[2]);
});
function end(e){
  if(!drag||drag.id!==e.pointerId)return;
  const now=offsets.get(drag.g);
  if(now[0]!==drag.old[0]||now[1]!==drag.old[1])history.push([drag.g,...drag.old]);
  drag.g.classList.remove('active');drag=null;
  status.textContent='Position updated. Export when ready.';
}
root.addEventListener('pointerup',end);root.addEventListener('pointercancel',end);
document.querySelector('#undo').onclick=()=>{const h=history.pop();if(h){apply(...h);select(h[0]);}};
document.querySelector('#reset').onclick=()=>{for(const g of groups)apply(g,0,0,1);history.length=0;select(null);status.textContent='Original layout restored.'};
document.querySelector('#zoom').onchange=e=>paper.style.width=e.target.value+'%';
function exportedSVG(){
  const clone=root.cloneNode(true);
  clone.querySelectorAll('[data-editor-hit]').forEach(x=>x.remove());
  clone.querySelectorAll('.drag-target').forEach(x=>{x.removeAttribute('class');x.removeAttribute('data-original-transform');});
  // Expand export if an edited element was moved beyond the original canvas.
  const v=root.viewBox.baseVal;
  let left=v.x,top=v.y,right=v.x+v.width,bottom=v.y+v.height;
  const inv=root.getScreenCTM().inverse();
  for(const g of groups){
    const b=g.getBBox(), m=inv.multiply(g.getScreenCTM());
    for(const [x,y] of [[b.x,b.y],[b.x+b.width,b.y],[b.x,b.y+b.height],[b.x+b.width,b.y+b.height]]){
      const p=new DOMPoint(x,y).matrixTransform(m);
      left=Math.min(left,p.x-5);top=Math.min(top,p.y-5);right=Math.max(right,p.x+5);bottom=Math.max(bottom,p.y+5);
    }
  }
  const w=right-left,h=bottom-top;
  clone.setAttribute('viewBox',[left,top,w,h].join(' '));
  clone.setAttribute('width',w+'pt');clone.setAttribute('height',h+'pt');
  return {text:new XMLSerializer().serializeToString(clone),w,h};
}
function download(blob,name){
  const url=URL.createObjectURL(blob), a=document.createElement('a');
  a.href=url;a.download=name;document.body.appendChild(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),2000);
}
document.querySelector('#svg').onclick=()=>{
  const ex=exportedSVG();download(new Blob([ex.text],{type:'image/svg+xml;charset=utf-8'}),'__NAME___edited.svg');
};
document.querySelector('#png').onclick=async()=>{
  const btn=document.querySelector('#png');btn.disabled=true;status.textContent='Rendering PNG…';
  let url;
  try {
    const ex=exportedSVG(),dpi=Number(document.querySelector('#dpi').value);
    const w=Math.round(ex.w*dpi/72),h=Math.round(ex.h*dpi/72);
    if(w*h>90000000)throw Error('Image too large. Choose a lower DPI.');
    const canvas=document.createElement('canvas');canvas.width=w;canvas.height=h;
    const ctx=canvas.getContext('2d');ctx.fillStyle='white';ctx.fillRect(0,0,w,h);
    url=URL.createObjectURL(new Blob([ex.text],{type:'image/svg+xml;charset=utf-8'}));
    const im=new Image();im.src=url;await im.decode();ctx.drawImage(im,0,0,w,h);
    const blob=await new Promise(resolve=>canvas.toBlob(resolve,'image/png'));
    if(!blob)throw Error('PNG rendering failed.');
    // Set physical resolution metadata (PNG pHYs chunk) to match the selected DPI.
    const bytes=new Uint8Array(await blob.arrayBuffer());
    const pixelsPerMeter=Math.round(dpi/0.0254);
    const chunk=new Uint8Array(21), dv=new DataView(chunk.buffer);
    dv.setUint32(0,9);chunk.set([112,72,89,115],4);dv.setUint32(8,pixelsPerMeter);dv.setUint32(12,pixelsPerMeter);chunk[16]=1;
    let crc=0xffffffff;
    for(let i=4;i<17;i++){crc^=chunk[i];for(let j=0;j<8;j++)crc=(crc>>>1)^((crc&1)?0xedb88320:0);}
    dv.setUint32(17,(crc^0xffffffff)>>>0);
    const parts=[bytes.slice(0,8)];let pos=8;
    while(pos+12<=bytes.length){
      const len=new DataView(bytes.buffer,bytes.byteOffset+pos,4).getUint32(0);
      const type=String.fromCharCode(...bytes.slice(pos+4,pos+8));
      const next=pos+12+len;
      if(type!=='pHYs')parts.push(bytes.slice(pos,next));
      if(type==='IHDR')parts.push(chunk);
      pos=next;
    }
    download(new Blob(parts,{type:'image/png'}),'__NAME___edited_'+dpi+'dpi.png');
    status.textContent='PNG exported: '+w+' × '+h+' pixels.';
  }catch(err){status.textContent=err.message;}finally{if(url)URL.revokeObjectURL(url);btn.disabled=false;}
};
})();
</script></body></html>"""
    return template.replace("__SVG__", svg).replace("__NAME__", f"{station}_{start}_{end}")


def main():
    st.title("Marchfeld – Data Dashboard")
    st.sidebar.header("Monitoring station")
    station = st.sidebar.radio("Select monitoring station", STATIONS, label_visibility="collapsed")
    st.sidebar.divider()
    st.caption(f"Monitoring station {station}")
    path = Path(__file__).with_name(f"{station}.xlsx")
    uploaded = st.sidebar.file_uploader(f"Alternative {station} Excel file", type=["xlsx"], key=f"upload_{station}")
    if uploaded is None and not path.exists():
        st.error(f"{station}.xlsx not found. Upload the workbook or place it next to app.py.")
        return
    data = uploaded.getvalue() if uploaded else path.read_bytes()
    start, end = st.sidebar.slider("Year range", 2000, 2035, (2016, 2026))
    st.sidebar.subheader("Parameters")
    labels = {'temperature': 'Temperature', 'bodenbearbeitung': 'Soil tillage', 'duenger': 'Fertilization', 'pflanzenhoehe': 'Plant height', 'chlorid': 'Chloride', 'bromid': 'Bromide', 'beregnung': 'Irrigation', 'fruchtfolge': 'Crop rotation', 'nitrat_saugkerze': 'Nitrate suction cup', 'nitrat_sickerwanne': 'Nitrate lysimeter', 'klimadaten': 'Precipitation', 'sickerwassermenge': 'Seepage water', 'n_frachten': 'N loads'}
    options = {key: st.sidebar.checkbox(label, value=True) for key, label in labels.items()}
    options["nmin"] = st.sidebar.checkbox("Nmin", value=True)
    try:
        fig = generate_chart(data, start, end, options, station)
        st.caption("Click an object and adjust Object size (25–200%), or drag it. Data and axes remain fixed.")
        components.html(editor_html(fig, start, end, station), height=1050, scrolling=True)
        with st.expander("Original unedited downloads"):
            for fmt in ("png", "tiff"):
                buf = io.BytesIO()
                fig.savefig(buf, format=fmt, dpi=300, bbox_inches="tight")
                st.download_button(f"Download original {fmt.upper()}", buf.getvalue(), file_name=f"{station}_{start}_{end}.{fmt}", mime=f"image/{fmt}")
        plt.close(fig)
    except Exception as exc:
        plt.close("all")
        st.error(f"Could not generate diagram: {exc}")
        st.caption(f"Please check the sheet names and column assignments in {station}.xlsx.")

if __name__ == "__main__":
    main()
