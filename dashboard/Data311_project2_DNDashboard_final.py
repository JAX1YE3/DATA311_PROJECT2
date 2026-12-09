import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import pydeck as pdkpyht
import plotly.graph_objects as go

#page configuration
st.set_page_config(layout = "wide", page_title="Cal Poly Humboldt Regional Commute App")

#this session is a placeholder for performance, real data will come 
#when Track B is in
#@st.cache_data
#set title
st.title("Cal Poly Humboldt Student Regional Commute & Car-Cost Calculator")
#map layout with routes 
#map data
map_df = pd.read_csv("region_routing_table.csv")

map_container = st.container()
with map_container:
    st.header("Regional Map of Humboldt Area")
    st.subheader("Student Commute Routes to Cal Poly Humboldt")
    
    # Cal Poly Humboldt coordinates
    cph_lat = 40.8763
    cph_lon = -124.0785

    # 2. Create the base scatter map
    map_figure = px.scatter_map(
        map_df,
        lat="Latitude",
        lon="Longitude",
        hover_name="Region",
        text="Region",
        color="Population",
        size="Population",
        color_continuous_scale=px.colors.sequential.Viridis_r, 
        size_max=30,
        zoom=8.5, # Slightly zoomed out so Fortuna & Trinidad both fit nicely!
        center={"lat": 40.83, "lon": -124.10},
        height=450
    )
    selected_region_map = st.selectbox("Select a region to highlight on the map: ", map_df["Region"].unique())
    selected_row_map = map_df[map_df["Region"]==selected_region_map].iloc[0]
    sorted_df = map_df.copy()
    sorted_df["is_selected"] = sorted_df["Region"] == selected_region_map
    sorted_df = sorted_df.sort_values(by="is_selected") 

    # 3. Draw vectors from each Region/Bus Stop to Cal Poly Humboldt
    for _, row in sorted_df.iterrows():
        # Only draw a vector if a bus is available
        if row["Bus Available"]:
            is_selected = row["is_selected"]
            #highlighter
            line_color = "#df6c06" if is_selected else "royalblue"
            line_width = 5 if is_selected else 2.5
            line_opacity = 1.0 if is_selected else 0.75
            marker_size = 13 if is_selected else 9


            mid_lat = (row["Latitude"] + cph_lat) / 2
            mid_lon = (row["Longitude"] + cph_lon) / 2
            
            # Format CO2 cleanly just like your metrics_df
            bus_co2 = "N/A" if pd.isna(row["Avg Bus CO2e"]) else f"{row['Avg Bus CO2e']:.2f} kg"
            bus_dist = f"{row['Bus Stop to Campus (mi)']:.2f} mi"
            
            hover_label = (
                f"<b>{row['Region']} ➔ Cal Poly Humboldt</b><br>"
                f"Nearest Stop: {row['Nearest Bus Stop']}<br>"
                f"Bus Stop to Campus: {bus_dist}<br>"
                f"Avg Bus CO2e: {bus_co2}"
            )
            
            map_figure.add_trace(
                go.Scattermap(
                    mode="lines",
                    lon=[row["Longitude"], mid_lon, cph_lon],
                    lat=[row["Latitude"], mid_lat, cph_lat],
                    line=dict(width=line_width, color=line_color),
                    marker = dict(size=marker_size, color=line_color, opacity=line_opacity),
                    opacity=line_opacity,
                    name=f"{row['Region']} Route",
                    hoverinfo="text",
                    hovertext=["", hover_label, ""],
                    showlegend=False
                )
            )

    # 4. Add a destination pin for Cal Poly Humboldt
    map_figure.add_trace(
        go.Scattermap(
            mode="markers+text",
            lon=[cph_lon],
            lat=[cph_lat],
            marker=dict(size=16, color="orange", symbol = "star"),
            text=["Cal Poly Humboldt"],
            textposition="top right",
            name="Cal Poly Humboldt Campus",
            hoverinfo="text",
            hovertext="Cal Poly Humboldt (Student Destination)"
        )
    )

    # 5. Map styling
    map_figure.update_layout(
        map_style="open-street-map",
        margin={"r": 0, "t": 0, "l": 0, "b": 0}
    )
    st.plotly_chart(map_figure, width = "stretch")


regional_details_container = st.container()
with regional_details_container:
    #region panel
    st.header("Student Regional Details With Preferences") #fill in with group data
    #this will be a select box to check within each region and grabbing its row
    info_column1, info_column2 = st.columns(2)
    with info_column1:
        selected = st.selectbox("Select a region to view details: ", map_df["Region"])
    with info_column2:    
        selected_row = map_df[map_df["Region"]==selected].iloc[0]
        #dynamically sorts what user wants to see and their desired output
        st.metric(label="Student Population", value=f"{selected_row['Population']:,}")
    #dynamic columns in the panel
    column1,column2 = st.columns(2)
    with column1:
        
        # selected region's bar chart where selected_df = data most useful for the user in a dataframe
        selected_df = pd.DataFrame({
            "Mode of Transport":["Walking","Driving","Transit/Bus"],
            "Percentage": [selected_row["Walk (%)"], selected_row["Drive (%)"],selected_row["Bus (%)"]]
        })
        #figure creation using the dataframe created
        selected_figure = px.bar(selected_df, x = "Mode of Transport", y = "Percentage", title = f" Students' Desired Mode of Transportation Specification in {selected}")
        #design and cleanliness feature
    st.plotly_chart(selected_figure, width = "stretch")

    with column2:
    # 1. Metrics data dictionary (all lists must have 3 items!)
        metrics = { 
        "Measurements in": ["Time (Mins)", "Distance (Miles)", "CO2 Emissions (Kg)"],
        "Walking": [
            selected_row["Walk Time (min)"],
            selected_row["Walk Distance (mi)"],
            selected_row["Avg Walk CO2e"]  # <-- Added the 3rd item here
        ],
        "Driving": [
            selected_row["Drive Time (min)"],
            selected_row["Drive Distance (mi)"],
            selected_row["Avg Drive CO2e"]
        ]
        }

    # 2. Check boolean False (not string "False")
    if not selected_row["Bus Available"]:
        metrics["Bus"] = ["No commute available", "No commute available", "No commute available"]
        st.warning("No bus available")
    else:
        metrics["Bus"] = [
            selected_row["Nearest Bus Stop"],
            selected_row["Bus Stop to Campus (mi)"], # Changed to campus distance to match Driving/Walking
            selected_row["Avg Bus CO2e"]
        ]

    # 3. Create the DataFrame
    metrics_df = pd.DataFrame(metrics)

    # 4. Format numbers cleanly and replace missing values (NaN) with "N/A"
    for col in ["Walking", "Driving", "Bus"]:
        metrics_df[col] = metrics_df[col].apply(
            lambda x: "N/A" if pd.isna(x) else (x if isinstance(x, str) else f"{x:.2f}")
        )

    st.table(metrics_df)

# CAR INFO and COST CALCULATOR
st.header("Student and Faculty Cars' Cost and Emissions Calculator")
st.subheader("Student and Faculty Commute Metrics in Time, Distance, and Emissions") #emissions maybe, it depends on the data received or a specific calculation using details for commute

#online given permit prices for Cal Poly Humboldt
student_permit_pricing = {
    "Year Permit": 315.00,
    "Semester Permit (Fall or Spring)": 157.50,
    "Semester Evening Permit (Valid after 5 PM)": 58.00,
    "Semester Motorcycle Permit": 40.00,
    "Daily Permit": 5.0,
    "Meter Spaces (Hourly Rate)": 0.75,
    "Full Summer Permit (Valid June 1 - July 31)": 105.0,
    "Summer Motorcycle Permit": 16.0
} 
faculty_permit_pricing = {
    "Academic Year Permits":{
        "Non-Rep & MPP": 315.0,
        "Unit 1": 315.0,
        "Units 2, 5, 7, 9": 116.2,
        "Unit 3": 124.61,
        "Unit 4": 270.0,
        "Unit 6": 225.0,
        "Unit 8": 315.0,
        "Unit 11": 315.0
    },
    "Single Semester Permits":{
        "Non-Rep & MPP": 157.5,
        "Unit 1": 157.5,
        "Units 2, 5, 7, 9": 58.1,
        "Unit 3": 62.31,
        "Unit 4": 135.0,
        "Unit 6": 112.5,
        "Unit 8": 157.5,
        "Unit 11": 157.5        
    },
    "Academic Year Motorcycle Permits":{
        "Non-Rep & MPP": 80.0,
        "Unit 1": 80.0,
        "Units 2, 5, 7, 9": 29.04,
        "Unit 3": 31.16,
        "Unit 4": 68.0,
        "Unit 6": 57.0,
        "Unit 8": 80.0,
        "Unit 11": 80.0
    },
    "Single Semester Motorcycle Permits":{
        "Non-Rep & MPP": 40.0,
        "Unit 1": 40.0,
        "Units 2, 5, 7, 9": 14.52,
        "Unit 3": 15.58,
        "Unit 4": 34.0,
        "Unit 6": 28.5,
        "Unit 8": 40.0,
        "Unit 11": 40.0
    },
    "Single Semester Evening Permit":{
        "Non-Rep & MPP": 58.0,
        "Unit 1": 58.0,
        "Units 2, 5, 7, 9": 21.52,
        "Unit 3": 23.10,
        "Unit 4": 50.0,
        "Unit 6": 42.0,
        "Unit 8": 58.0,
        "Unit 11": 58.0
    },
    "Daily Permits":{
        "Non-Rep & MPP": 5.0,
        "Unit 1": 5.0,
        "Units 2, 5, 7, 9": 2.0,
        "Unit 3": 2.0,
        "Unit 4": 2.0,
        "Unit 6": 2.0,
        "Unit 8": 5.0,
        "Unit 11": 5.0
    },
    "Hourly Metered Spaces":{
        "Non-Rep & MPP": 0.75,
        "Unit 1": 0.75,
        "Units 2, 5, 7, 9": 0.75,
        "Unit 3": 0.75,
        "Unit 4": 0.75,
        "Unit 6": 0.75,
        "Unit 8": 0.75,
        "Unit 11": 0.75
    },
    "Summer Full":{
        "Non-Rep & MPP": 105.0,
        "Unit 1": 105.0,
        "Units 2, 5, 7, 9": 38.73,
        "Unit 3": 40.76,
        "Unit 4": 90.0,
        "Unit 6": 75.0,
        "Unit 8": 105.0,
        "Unit 11": 105.0
    },
    "Summer Motorcycle Permits":{
        "Non-Rep & MPP": 16.0,
        "Unit 1": 16.0,
        "Units 2, 5, 7, 9": 5.81,
        "Unit 3": 6.23,
        "Unit 4": 13.6,
        "Unit 6": 11.40,
        "Unit 8": 16.0,
        "Unit 11": 16.0
    }
}

#column containers
column_containers = st.container()
with column_containers:
    column_container1,column_container2,column_container3 = st.columns(3)
    with column_container1:
        days_per_wk_commuting = st.number_input("Days per week you plan to commute: ", min_value = 1, max_value = 7, value = 4)
        weeks_per_semester = st.number_input("Weeks per semester: ", min_value = 1, max_value = 20, value = 16)
    with column_container2:
        car_mpg = st.number_input("What is your car's Miles per Gallon(mpg): ", min_value = 1.0, max_value = 40.0)
        current_gas_price = st.number_input("Current gas price per gallon($): ", min_value = 1.0, max_value = 10.0)
    with column_container3:
        #this code assumes faculty/ staff and admin pay the same amount 
        #or the same amount applies to admins
        role = st.radio("Select Role for Parking:", ["Student"," Faculty, Staff/Admin"])
        if role == "Student":
            student_permit_type = st.selectbox("Select Permit Type: ", list(student_permit_pricing.keys()))
            student_permit_price = student_permit_pricing[student_permit_type]

            permit_type = student_permit_type
            permit_price = student_permit_price
        else:
            category_permit = st.selectbox("Select Permit Category: ", list(faculty_permit_pricing.keys()))
            category_unit_pricing = st.selectbox("Select Preffered Parking Permit Type: ", list(faculty_permit_pricing[category_permit].keys()))
            faculty_permit_price = faculty_permit_pricing[category_permit][category_unit_pricing]
            faculty_permit_type = f"{category_permit} ({category_unit_pricing})"

            permit_type = faculty_permit_type
            permit_price = faculty_permit_price

# formula using inputs goes here
distance = selected_row["Drive Distance (mi)"]

#from the user inputs from above
total_miles = distance * 2 * days_per_wk_commuting * weeks_per_semester
gallons_used = total_miles/car_mpg
calculated_commute_cost = (gallons_used * current_gas_price) + permit_price
# emission costs
driving_co2_emissions = 8.887 #in kg/gallon according to CO2e EPA factor 
#adding conversion to lbs
kg_to_lbs_converter = 2.20462262
co2e_emissions = gallons_used * driving_co2_emissions * kg_to_lbs_converter
#display results
result_conatiner = st.container()
with result_conatiner:
    st.subheader("Resulting Analysis")
    result_column1, result_column2, result_column3 = st.columns(3)
    result_column2.metric("Calculated Commute Cost", f"${calculated_commute_cost:.2f}")
    result_column3.metric("Total CO2e Emissions",f"{co2e_emissions:.2f} lbs CO2e")
    result_column1.metric("Permit Price", f"${permit_price:.2f}")

#survey code can go here









