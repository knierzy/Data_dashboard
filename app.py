import io
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.dates import YearLocator, DateFormatter, AutoDateLocator, ConciseDateFormatter, date2num
from matplotlib.ticker import MaxNLocator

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

    layout = options.get("layout", {})
    auto = layout.get("auto", True)
    width = layout.get("width", 14)
    height = layout.get("height", 4.5)
    font = layout.get("font", 13)
    spacing = layout.get("spacing", 0.35)
    mode = layout.get("legend", "Automatic")
    adaptive_y = layout.get("adaptive_y", False)
    active = [show_temperature or show_beregnung or show_klimadaten,
              show_fruchtfolge or show_pflanzenhoehe or show_bodenbearbeitung or show_duenger,
              bool(selected_parameters),
              show_nitrat_saugkerze or show_nitrat_sickerwanne or show_chlorid or show_bromid or show_sickerwassermenge or show_n_frachten]
    fig, ax = plt.subplots(4, 1, figsize=(width, height * 4), sharex=True)
    fig.subplots_adjust(left=.14, right=.85, top=.94, bottom=.08, hspace=spacing)
    span_days = (pd.Timestamp(f'{end_year}-12-31') - pd.Timestamp(f'{start_year}-01-01')).days + 1
    def bw(days):
        return min(days, max(.3, span_days / (width * 15))) if auto else days
    crop_axis = None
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
        ax0_secondary.bar(df_beregnung['Date'], df_beregnung['Rain amount mm'], width=bw(7), color='aquamarine', alpha=0.95)
    if show_klimadaten:
        ax0_secondary.bar(df_klimadaten['Date'], df_klimadaten['Precipitation'], width=bw(2), color='blue', alpha=0.5)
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

    if show_bodenbearbeitung:
        ax[1].plot([], [], color="orange", label="Soil Tillage")

    # Zeichne die Düngemittel-Balken auf der sekundären Achse mit einem niedrigeren zorder
    if show_duenger:
        ax_duenger = ax[1].twinx()  # Sekundäre Achse erstellen
        ax_duenger.invert_yaxis()  # Y-Achse invertieren
        ax_duenger.set_ylim(80, 0)  # Setze die Grenzen von 80 bis 0
        ax_duenger.set_ylabel('Fertilization in kg N ha$^{-1}$', color='saddlebrown', fontsize=14)
        ax_duenger.grid(False)

        bar_width = bw(15)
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

    # Crop labels are rendered on a dedicated strip, never over measurements.
    if show_fruchtfolge and not fruchtfolge_df.empty:
        crop_axis = fig.add_axes([.14,.5,.71,.05], sharex=ax[1])
        crop_axis.set_axis_off()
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



        # Remove the independent x-axis for the third plot
        for i, depth in enumerate(depths):
            dates = nmin_data['Date']
            values = pd.to_numeric(nmin_data[depth], errors='coerce')

            # Create 2D grid with repeated values for contour plotting
            X, Y = np.meshgrid(dates, [i, i + 1])  # Use the same X (dates) as the other plots
            Z = np.vstack([values, values])

            # Create the contour plot using the custom colormap and adjusted levels
            contour = ax[2].contourf(X, Y, Z, levels=levels, cmap=cmap, vmin=global_min, vmax=global_max)
        ax[2].set_yticks([.5, 1.5, 2.5], titles)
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
        ax[3].axhline(y=50, color='crimson', linestyle='--', label="Drinking water nitrate threshold (50 mg/L)")
        ax[3].set_title(f'M10 - Nitrate in Seepage Water and N loads',
                        fontsize=20)
        ax[3].set_xlabel('')
        ax[3].set_ylabel('Concentration (mg l$^{-1}$)', fontsize=16)
        ax[3].tick_params(axis='y', labelsize=14)  # Ändern Sie labelsize auf die gewünschte Schriftgröße, z.B. 14, 16 etc.
        ax[3].set_ylim(0, 300)  # Begrenze die y-Achse auf 0 bis 300 mg/L
        ax[3].grid(True)

    if show_sickerwassermenge and not df_sickerwasser.empty:
        sickerwasser_bars = ax3.bar(df_sickerwasser['Date'], df_sickerwasser['Seepage water amount'], width=bw(5),
                                    color='royalblue', alpha=0.7, label='seepage water')

        # Plot N-loads bars on the secondary y-axis
    if show_n_frachten and not df_n_frachten.empty:
        n_frachten_bars = ax3.bar(df_n_frachten['Date'], df_n_frachten['N-loads'], width=bw(20), color='brown',
                                  alpha=0.5, label='N loads biannual')



    # Add legend for Seepage Water and N-loads
    handles, labels = ax[3].get_legend_handles_labels()
    if show_sickerwassermenge and not df_sickerwasser.empty and not any("Seepage water amount" in label for label in labels):
        handles.append(sickerwasser_bars[0])
        labels.append('Seepage water amount')
    if show_n_frachten and not df_n_frachten.empty and not any("N loads biannual" in label for label in labels):
        handles.append(n_frachten_bars[0])
        labels.append('N loads biannual')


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


    ax[0].set_title("M10 - Temperature, Precipitation and Irrigation")
    ax[2].set_title("M10 - Plant-available Nitrogen (Nmin)")
    ax[3].set_title("M10 - Nitrate in Seepage Water and N loads")
    # Reflow only the active panels, reserving room outside the data areas.
    if not any(active):
        plt.close(fig)
        raise ValueError("Select at least one parameter.")
    twins = {0: [ax0_secondary], 1: [ax_duenger] if show_duenger else [], 2: [], 3: [ax3]}
    visible = [i for i, on in enumerate(active) if on]
    n = len(visible)
    legends = {}
    if show_bodenbearbeitung:
        legends[1] = ax[1].get_legend_handles_labels()
    if handles:
        legends[3] = (handles, labels)
    if adaptive_y:
        for i in (1, 3):
            ax[i].relim()
            ax[i].autoscale(enable=True, axis="y")
            ax[i].set_ylim(bottom=0)
        if show_duenger:
            ax_duenger.relim()
            ax_duenger.autoscale(enable=True, axis="y")
            upper = max(1, ax_duenger.get_ylim()[0], ax_duenger.get_ylim()[1])
            ax_duenger.set_ylim(upper, 0)
    # Choose compact date ticks according to the actual selected span.
    if auto:
        locator = AutoDateLocator(minticks=4, maxticks=max(5, int(width)), interval_multiples=True)
        ax[0].xaxis.set_major_locator(locator)
        ax[0].xaxis.set_major_formatter(ConciseDateFormatter(locator))
    for i in range(4):
        if not active[i]:
            ax[i].set_visible(False)
            for twin in twins[i]:
                twin.set_visible(False)
    # First pass determines crop-label widths in physical inches.
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    crop_rows = []
    if crop_axis is not None:
        from matplotlib.font_manager import FontProperties
        fp = FontProperties(size=font, weight="bold")
        plot_width = width * .71 * fig.dpi
        ends = []
        for _, row in fruchtfolge_df.sort_values("Start").iterrows():
            left = max(row.Start, min_date)
            right = min(row.End, max_date)
            center = (left + (right-left)/2)
            label = str(row.Crop)
            w = renderer.get_text_width_height_descent(label, fp, False)[0] + 14
            # Keep full labels, wrapping only when wider than the full strip.
            if w > plot_width:
                import textwrap
                label = "\n".join(textwrap.wrap(label, max(8, int(len(label)*plot_width/w))))
                w = max(renderer.get_text_width_height_descent(t, fp, False)[0] for t in label.splitlines()) + 14
            x = (center-min_date).total_seconds() / (max_date-min_date).total_seconds() * plot_width
            x = min(max(x, w/2), plot_width-w/2)
            lane = next((j for j,e in enumerate(ends) if e+8 <= x-w/2), len(ends))
            if lane == len(ends): ends.append(x+w/2)
            else: ends[lane] = x+w/2
            crop_rows.append((left,right,center,label,x/plot_width,lane))
    lane_count = max([r[-1]+1 for r in crop_rows] or [0])
    crop_extra = lane_count * max(.42, font/72*2.8) if crop_rows else 0
    # Reserve legend space outside by default: no occlusion of data even on twin axes.
    outside = mode in ("Automatic", "Outside diagram")
    legend_heights = {i: (len(v[1])+1)//2 * (font/72*1.6) + .20 for i,v in legends.items()} if outside else {}
    gaps = max(.35, height*spacing*.55)
    total = .65 + n*(height+.50) + max(0,n-1)*gaps + crop_extra + sum(legend_heights.values())
    fig.set_size_inches(width,total)
    top = total-.30
    for i in visible:
        top -= .50
        if outside and i in legends:
            top -= legend_heights[i]
        if i == 1: top -= crop_extra
        bottom = top-height
        pos = [.14,bottom/total,.71,height/total]
        ax[i].set_position(pos)
        for twin in twins[i]: twin.set_position(pos)
        ax[i].title.set_fontsize(font+3)
        ax[i].set_title(ax[i].get_title(), fontsize=font+3, y=1+((crop_extra if i==1 else 0)+legend_heights.get(i,0)+.10)/height, pad=2)
        for a in [ax[i]]+twins[i]:
            a.tick_params(labelsize=font)
            a.yaxis.label.set_size(font)
        ax[i].tick_params(axis="x",labelbottom=i==visible[-1])
        if i in legends:
            h,l=legends[i]
            if outside:
                ax[i].legend(h,l,loc="lower center",bbox_to_anchor=(.5,1.01+(crop_extra/height if i==1 else 0)),ncol=2,fontsize=font*.82,frameon=False)
            else:
                ax[i].legend(h,l,loc={"Upper left":"upper left","Upper right":"upper right"}.get(mode,"best"),fontsize=font*.82)
        top=bottom-gaps
    if crop_axis is not None:
        if crop_rows:
            crop_axis.set_axes_locator(None)
            p=ax[1].get_position()
            crop_axis.set_position([p.x0,p.y1,p.width,crop_extra/total])
            crop_axis.set_ylim(0, lane_count)
            for left,right,center,label,x,lane in crop_rows:
                crop_axis.plot([left,right],[lane+.15]*2,color="darkgreen",lw=3,clip_on=True)
                crop_axis.annotate(label,xy=(center,lane+.15),xytext=(x,(lane+.62)/lane_count),textcoords="axes fraction",ha="center",va="center",fontsize=font,weight="bold",arrowprops=dict(arrowstyle="-",lw=.5,color="gray"))
        else:
            crop_axis.set_visible(False)
    if cax is not None:
        p=ax[2].get_position()
        cax.set_position([.87,p.y0,.018,p.height])
        cax.tick_params(labelsize=font)
        cax.yaxis.label.set_size(font)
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
    with st.sidebar.expander("Diagram settings", expanded=True):
        options["layout"] = dict(
            auto=st.checkbox("Automatic layout optimization", value=True),
            width=st.slider("Figure width (inches)", 10, 24, 14),
            height=st.slider("Height per subplot (inches)", 3.0, 8.0, 4.5, .5),
            font=st.slider("Font size (pt)", 9, 18, 13),
            spacing=st.slider("Subplot spacing", .15, .80, .35, .05),
            legend=st.selectbox("Legend position", ["Automatic", "Outside diagram", "Upper left", "Upper right"]),
            adaptive_y=st.checkbox("Adaptive Y-axis scaling", value=False))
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
