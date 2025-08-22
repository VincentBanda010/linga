# [file name]: dashboard.py
import streamlit as st
import geopandas as gpd
import folium
from streamlit_folium import folium_static
import os
import pandas as pd
import plotly.express as px
import numpy as np
from config import config

# Page configuration
st.set_page_config(
    page_title="Linga - Malawi Maize Field Intelligence",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for professional styling
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        color: #1E8449;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #F8F9F9;
        padding: 1.5rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1E8449;
        margin-bottom: 1rem;
    }
    .region-select {
        background-color: #EAEDED;
        padding: 1rem;
        border-radius: 0.5rem;
    }
    .stButton button {
        background-color: #1E8449;
        color: white;
        font-weight: bold;
        border-radius: 0.5rem;
        padding: 0.5rem 1rem;
        width: 100%;
    }
    .footer {
        text-align: center;
        margin-top: 2rem;
        color: #7F8C8D;
        font-size: 0.8rem;
    }
    .real-data-badge {
        background-color: #27AE60;
        color: white;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        font-weight: bold;
    }
    .comparison-positive {
        color: #27AE60;
        font-weight: bold;
    }
    .comparison-negative {
        color: #E74C3C;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

class LingaDashboard:
    def __init__(self):
        from agwaa_client import AGWAAClient
        self.client = AGWAAClient(config.agwaa_api_key)
        self.countries_data = self.client.get_countries()
        
        # Malawi-specific coordinates
        self.countries = {
            "Malawi": {"center": [-13.5, 34], "zoom": 7},
            "Benin": {"center": [9.3077, 2.3158], "zoom": 6},
            "Senegal": {"center": [14.4974, -14.4524], "zoom": 6},
            "Ghana": {"center": [7.9465, -1.0232], "zoom": 6},
            "Uganda": {"center": [1.3733, 32.2903], "zoom": 6}
        }
    
    def get_available_years(self, country, crop):
        """Get available years for the selected country and crop"""
        return self.client.get_available_years(country, crop)
    
    def load_data(self, country, year, crop):
        """Load field data from GeoTIFF files"""
        try:
            verification = self.client.verify_data_source(country, year, crop)
            
            if verification.get("is_real_data"):
                gdf, stats = self.client.get_field_data(country, year, crop)
                return gdf, verification, stats
            else:
                # Fallback to sample data
                st.info("Real data available for Malawi Maize only.")
                return self.generate_sample_data(country), verification, {}
                
        except Exception as e:
            st.error(f"Error loading data: {e}")
            return None, {}, {}
    
    def generate_sample_data(self, country):
        """Generate sample data for non-Malawi countries"""
        from shapely.geometry import Polygon
        
        center = self.countries[country]["center"]
        fields = []
        
        for i in range(30):
            base_x = np.random.uniform(-1, 1) + center[1]
            base_y = np.random.uniform(-1, 1) + center[0]
            
            field = Polygon([
                (base_x, base_y),
                (base_x + np.random.uniform(0.01, 0.05), base_y),
                (base_x + np.random.uniform(0.01, 0.05), base_y + np.random.uniform(0.01, 0.05)),
                (base_x, base_y + np.random.uniform(0.01, 0.05))
            ])
            fields.append(field)
        
        gdf = gpd.GeoDataFrame({
            'field_id': range(1, 31),
            'area_ha': [np.random.uniform(0.5, 5) for _ in range(30)],
            'avg_production': [np.random.uniform(1.0, 5.0) for _ in range(30)],
            'geometry': fields
        }, crs="EPSG:4326")
        
        return gdf
    
    def create_map(self, gdf, country, is_real_data=False):
        """Create an interactive folium map with field boundaries"""
        if gdf is None or len(gdf) == 0:
            st.warning("No data available to display on map.")
            return None
            
        center = self.countries[country]["center"]
        m = folium.Map(
            location=center, 
            zoom_start=self.countries[country]["zoom"],
            tiles='OpenStreetMap',
            attr='Malawi Maize Production Data | © OpenStreetMap contributors'
        )
        
        # Add field boundaries to map
        for _, row in gdf.iterrows():
            try:
                sim_geo = gpd.GeoSeries(row['geometry']).simplify(tolerance=0.001)
                geo_j = sim_geo.to_json()
                
                # Create detailed popup with field information
                production_potential = row.get('avg_production', 0)
                total_production = row['area_ha'] * production_potential
                
                popup_text = f"""
                <div style="font-family: Arial; font-size: 12px;">
                    <b>Field ID:</b> {row['field_id']}<br>
                    <b>Area:</b> {row['area_ha']:.2f} ha<br>
                    <b>Production Potential:</b> {production_potential:.2f} t/ha<br>
                    <b>Estimated Yield:</b> {total_production:.2f} tons<br>
                    <b>Data Source:</b> {'Real Malawi Maize Data' if is_real_data else 'Sample Data'}
                </div>
                """
                
                # Color based on production potential
                if production_potential > 6:
                    color = '#27AE60'  # Green for high production
                elif production_potential > 3:
                    color = '#F39C12'  # Orange for medium production
                else:
                    color = '#E74C3C'  # Red for low production
                
                folium.GeoJson(
                    geo_j,
                    style_function=lambda x, color=color: {
                        'fillColor': color,
                        'color': color,
                        'weight': 1.5,
                        'fillOpacity': 0.3
                    },
                    popup=folium.Popup(popup_text, max_width=300)
                ).add_to(m)
            except Exception as e:
                continue
        
        # Add layer control
        folium.LayerControl().add_to(m)
        
        return m
    
    def create_production_chart(self, size_distribution, title):
        """Create a bar chart"""
        if not size_distribution:
            return None
            
        categories = list(size_distribution.keys())
        counts = list(size_distribution.values())
        
        fig = px.bar(
            x=categories,
            y=counts,
            labels={'x': 'Category', 'y': 'Count'},
            title=title,
            color_discrete_sequence=['#27AE60']
        )
        fig.update_layout(
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            font=dict(size=12)
        )
        return fig
    
    def create_yield_scatter(self, gdf):
        """Create a scatter plot of field size vs yield"""
        if gdf is None or len(gdf) == 0:
            return None
            
        fig = px.scatter(
            gdf,
            x='area_ha',
            y='avg_production',
            size='area_ha',
            color='avg_production',
            hover_data=['field_id'],
            labels={'area_ha': 'Field Area (ha)', 'avg_production': 'Yield Potential (t/ha)'},
            title='Field Size vs Yield Potential',
            color_continuous_scale='Viridis'
        )
        fig.update_layout(
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)'
        )
        return fig

    def create_comparison_metrics(self, comparison):
        """Create comparison metrics display"""
        if not comparison:
            return None
            
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            change_class = "comparison-positive" if comparison['field_count_change'] >= 0 else "comparison-negative"
            st.markdown(f"""
            <div class="metric-card">
                <h3>Field Count Change</h3>
                <h2 class="{change_class}">{comparison['field_count_change']:+,}</h2>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            change_class = "comparison-positive" if comparison['area_change_ha'] >= 0 else "comparison-negative"
            st.markdown(f"""
            <div class="metric-card">
                <h3>Area Change</h3>
                <h2 class="{change_class}">{comparison['area_change_ha']:+,.1f} ha</h2>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            change_class = "comparison-positive" if comparison['production_change'] >= 0 else "comparison-negative"
            st.markdown(f"""
            <div class="metric-card">
                <h3>Production Change</h3>
                <h2 class="{change_class}">{comparison['production_change']:+,.1f} tons</h2>
            </div>
            """, unsafe_allow_html=True)
        
        with col4:
            change_class = "comparison-positive" if comparison['yield_change'] >= 0 else "comparison-negative"
            st.markdown(f"""
            <div class="metric-card">
                <h3>Yield Change</h3>
                <h2 class="{change_class}">{comparison['yield_change']:+,.2f} t/ha</h2>
            </div>
            """, unsafe_allow_html=True)

def main():
    # Initialize dashboard
    dashboard = LingaDashboard()
    
    # Header
    st.markdown('<h1 class="main-header">🌾 Linga - Malawi Maize Field Intelligence</h1>', unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.markdown('<div class="region-select">', unsafe_allow_html=True)
        st.header("Data Selection")
        
        # Country selection
        country = st.selectbox(
            "Select Country",
            [c['country'] for c in dashboard.countries_data],
            index=0  # Malawi first
        )
        
        # Crop selection
        crop = st.selectbox(
            "Select Crop",
            ["Maize", "Cassava", "Rice", "Sorghum", "Wheat"],
            index=0  # Maize first
        )
        
        # Get available years
        available_years = dashboard.get_available_years(country, crop)
        
        # Year selection
        st.header("Time Period")
        if available_years:
            year = st.selectbox("Year", available_years, index=len(available_years)-1)
        else:
            year = st.slider("Year", 2020, 2024, 2023)
        
        # Year comparison
        st.header("Year Comparison")
        compare_years = st.checkbox("Enable Year Comparison")
        
        comparison_year = None
        if compare_years and available_years:
            comparison_year = st.selectbox(
                "Compare with Year", 
                [y for y in available_years if y != year],
                index=0
            )
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Additional information
        st.markdown("---")
        st.info("""
        **Data Sources:**
        - Real Malawi Maize Production GeoTIFF files
        - Field boundaries extracted from satellite imagery
        - Production potential estimates
        """)
        
        # Link to data directory
        data_path = dashboard.client.data_loader.base_path
        st.markdown(f"**Data Location:** `{os.path.abspath(data_path)}`")
    
    # Main content
    # Verify data source
    verification = dashboard.client.verify_data_source(country, year, crop)
    is_real_data = verification.get("is_real_data", False)
    
    # Display verification status
    if is_real_data:
        st.sidebar.success("✅ Using Real Malawi Maize Data")
        st.sidebar.info(f"File: {os.path.basename(verification.get('file_path', ''))}")
        st.sidebar.info(f"Year: {year}")
    else:
        st.sidebar.info("ℹ️ Using Demonstration Data")
        st.sidebar.info("Select 'Malawi' and 'Maize' for real data")
    
    # Load data
    gdf, verification_info, stats = dashboard.load_data(country, year, crop)
    
    # Header with real data badge
    header_text = f"Field Boundaries - {country} ({crop}, {year})"
    if is_real_data:
        header_text += " <span class='real-data-badge'>REAL DATA</span>"
    
    st.markdown(f"<h2>{header_text}</h2>", unsafe_allow_html=True)
    
    # Create tabs for different views
    tab1, tab2, tab3 = st.tabs(["Map View", "Statistics", "Year Comparison"])
    
    with tab1:
        # Map view
        col1, col2 = st.columns([2, 1])
        
        with col1:
            # Create and display map
            if gdf is not None and len(gdf) > 0:
                field_map = dashboard.create_map(gdf, country, is_real_data)
                if field_map:
                    folium_static(field_map, width=700, height=500)
                else:
                    st.warning("Could not create map visualization.")
            else:
                st.warning("No field boundary data available.")
        
        with col2:
            st.header("Field Statistics")
            
            if gdf is not None and len(gdf) > 0:
                # Display basic metrics
                col21, col22 = st.columns(2)
                
                with col21:
                    st.markdown(f"""
                    <div class="metric-card">
                        <h3>Total Fields</h3>
                        <h2>{len(gdf):,}</h2>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    st.markdown(f"""
                    <div class="metric-card">
                        <h3>Average Size</h3>
                        <h2>{gdf['area_ha'].mean():.1f} ha</h2>
                    </div>
                    """, unsafe_allow_html=True)
                
                with col22:
                    st.markdown(f"""
                    <div class="metric-card">
                        <h3>Total Area</h3>
                        <h2>{gdf['area_ha'].sum():.1f} ha</h2>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    if 'avg_production' in gdf.columns:
                        total_production = (gdf['area_ha'] * gdf['avg_production']).sum()
                        st.markdown(f"""
                        <div class="metric-card">
                            <h3>Total Production</h3>
                            <h2>{total_production:,.1f} tons</h2>
                        </div>
                        """, unsafe_allow_html=True)
    
    with tab2:
        # Statistics view
        if gdf is not None and len(gdf) > 0:
            col1, col2 = st.columns(2)
            
            with col1:
                # Size distribution
                size_bins = [0, 1, 2, 5, 10, 20, 50, 100, float('inf')]
                size_labels = ['<1 ha', '1-2 ha', '2-5 ha', '5-10 ha', '10-20 ha', '20-50 ha', '50-100 ha', '>100 ha']
                gdf['size_category'] = pd.cut(gdf['area_ha'], bins=size_bins, labels=size_labels)
                size_distribution = gdf['size_category'].value_counts().to_dict()
                
                if size_distribution:
                    size_chart = dashboard.create_production_chart(
                        size_distribution, 
                        'Field Size Distribution'
                    )
                    st.plotly_chart(size_chart, use_container_width=True)
            
            with col2:
                # Yield distribution
                if 'avg_production' in gdf.columns:
                    yield_bins = [0, 2, 4, 6, 8, 10, float('inf')]
                    yield_labels = ['<2 t/ha', '2-4 t/ha', '4-6 t/ha', '6-8 t/ha', '8-10 t/ha', '>10 t/ha']
                    gdf['yield_category'] = pd.cut(gdf['avg_production'], bins=yield_bins, labels=yield_labels)
                    yield_distribution = gdf['yield_category'].value_counts().to_dict()
                    
                    if yield_distribution:
                        yield_chart = dashboard.create_production_chart(
                            yield_distribution,
                            'Yield Potential Distribution'
                        )
                        st.plotly_chart(yield_chart, use_container_width=True)
            
            # Yield scatter plot
            if 'avg_production' in gdf.columns:
                scatter_chart = dashboard.create_yield_scatter(gdf)
                if scatter_chart:
                    st.plotly_chart(scatter_chart, use_container_width=True)
    
    with tab3:
        # Year comparison view
        if compare_years and comparison_year:
            st.header(f"Comparison: {year} vs {comparison_year}")
            
            comparison = dashboard.client.get_year_comparison(country, comparison_year, year, crop)
            
            if comparison:
                dashboard.create_comparison_metrics(comparison)
                
                # Percentage changes
                st.subheader("Percentage Changes")
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    pct = comparison['percentage_changes']['fields']
                    st.metric("Field Count", f"{pct:+.1f}%")
                
                with col2:
                    pct = comparison['percentage_changes']['area']
                    st.metric("Total Area", f"{pct:+.1f}%")
                
                with col3:
                    pct = comparison['percentage_changes']['production']
                    st.metric("Production", f"{pct:+.1f}%")
                
                with col4:
                    pct = comparison['percentage_changes']['yield']
                    st.metric("Yield", f"{pct:+.1f}%")
            else:
                st.warning("Could not generate comparison data.")
        else:
            st.info("Enable year comparison in the sidebar to see changes between years.")
    
    # Footer
    st.markdown("---")
    st.markdown('<div class="footer">Linga Field Delineation System • Powered by Real Malawi Maize Data • © 2024</div>', unsafe_allow_html=True)

if __name__ == "__main__":
    main()