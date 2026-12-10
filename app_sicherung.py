import io
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.dates import YearLocator, DateFormatter

st.set_page_config(page_title="Marchfeld Data Dashboard", layout="wide")

@st.cache_data
def read_excel(path, **kwargs):
    return pd.read_excel(io.BytesIO(path), **kwargs)

def generate_chart(fruchtfolge_file_path, start_year, end_year, options):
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
    nmin_df = read_excel(fruchtfolge_file_path, sheet_name='Nmin_M10')
    fruchtfolge_df = read_excel(fruchtfolge_file_path, sheet_name='Bew_M10')
    df_bodenbearbeitung = read_excel(fruchtfolge_file_path, sheet_name='Bew_M10')
    df_pflanzenhoehe = read_excel(pflanzenhoehe_file_path, sheet_name="Protokoll", header=None)
    df_pflanzenhoehe = df_pflanzenhoehe[[1, 7]]
    df_pflanzenhoehe.columns = ['Date', 'Plant height']
    df_pflanzenhoehe['Date'] = pd.to_datetime(df_pflanzenhoehe['Date'], format='%d.%m.%Y', errors='coerce', dayfirst=True)
    df_pflanzenhoehe['Plant height'] = pd.to_numeric(df_pflanzenhoehe['Plant height'], errors='coerce')

    # Read irrigation data
    df_beregnung = read_excel(fruchtfolge_file_path, sheet_name='Bew_M10', usecols=['Unnamed: 17', 'Unnamed: 18'])
    df_beregnung.columns = ['Date', 'Rain amount mm']
    df_beregnung['Rain amount mm'] = pd.to_numeric(df_beregnung['Rain amount mm'], errors='coerce')
    df_beregnung['Date'] = pd.to_datetime(df_beregnung['Date'], format='%d.%m.%Y', errors='coerce', dayfirst=True)

    # Read fertilizer data
    df_duenger = read_excel(fruchtfolge_file_path, sheet_name="Bew_M10")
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
        (fruchtfolge_df['Start'].dt.year >= start_year) & (fruchtfolge_df['End'].dt.year <= end_year)]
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
        ax[0].set_title('M10 - Temperature, Precipitation and Irrigation', fontsize=20)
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

            # Füge eine solide weiße Überdeckung hinzu
            ax[1].fill_between(
                [row['Start'], row['End']],
                label_y_position - 7, label_y_position + 7,  # Höhe des weißen Blocks
                color='white',
                zorder=6  # Höher als Balken, aber unter Text
            )

            # Erzeuge eine sichtbare Beschriftung mit deckendem Hintergrund
            ax[1].text(
                row['Start'] + pd.Timedelta(days=bar_width / 2),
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
        ax[1].set_title('M10 - Crop Rotation, Soil Tillage and Plant Height', fontsize=20)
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
        ax[2].set_title(f'M10- Plant-available Nitrogen (N$_{{\\mathrm{{min}}}}$)',  fontsize=20)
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

        ax[3].set_title(f'M10 - Nitrate in Seepage Water and N loads',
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


    return fig

def main():
    st.title("Marchfeld – Data Dashboard")
    st.caption("Monitoring station M10")
    path = Path(__file__).with_name("M10.xlsx")
    uploaded = st.sidebar.file_uploader("Alternative M10 Excel file", type=["xlsx"])
    if uploaded is None and not path.exists():
        st.error("M10.xlsx not found. Upload the workbook or place it next to app.py.")
        return
    data = uploaded.getvalue() if uploaded else path.read_bytes()
    start, end = st.sidebar.slider("Year range", 2000, 2035, (2016, 2026))
    st.sidebar.subheader("Parameters")
    labels = {'temperature': 'Temperature', 'bodenbearbeitung': 'Soil tillage', 'duenger': 'Fertilization', 'pflanzenhoehe': 'Plant height', 'chlorid': 'Chloride', 'bromid': 'Bromide', 'beregnung': 'Irrigation', 'fruchtfolge': 'Crop rotation', 'nitrat_saugkerze': 'Nitrate suction cup', 'nitrat_sickerwanne': 'Nitrate lysimeter', 'klimadaten': 'Precipitation', 'sickerwassermenge': 'Seepage water', 'n_frachten': 'N loads'}
    options = {key: st.sidebar.checkbox(label, value=True) for key, label in labels.items()}
    options["nmin"] = st.sidebar.checkbox("Nmin", value=True)
    try:
        fig = generate_chart(data, start, end, options)
        st.pyplot(fig)
        for fmt in ("png", "tiff"):
            buf = io.BytesIO()
            fig.savefig(buf, format=fmt, dpi=300, bbox_inches="tight")
            st.download_button(f"Download {fmt.upper()}", buf.getvalue(), file_name=f"M10_{start}_{end}.{fmt}", mime=f"image/{fmt}")
        plt.close(fig)
    except Exception as exc:
        plt.close("all")
        st.error(f"Could not generate diagram: {exc}")
        st.caption("Please check the sheet names and column assignments in M10.xlsx.")

if __name__ == "__main__":
    main()

