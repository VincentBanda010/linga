# agwaa_downloader.py
import requests
import os

class AGWAADownloader:
    def __init__(self, country="Malawi"):
        self.base_url = "https://www.aagwa.org"
        self.country = country
        self.session = requests.Session()
        
    def download_geotiff(self, region, output_path):
        """Download GeoTIFF data for a specific region"""
        # Construct API endpoint based on AGWAA documentation
        url = f"{self.base_url}/{self.country}/data/download?region={region}&format=tif"
        
        try:
            response = self.session.get(url, stream=True)
            if response.status_code == 200:
                with open(output_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
                print(f"Downloaded: {output_path}")
                return True
            else:
                print(f"Failed to download: {response.status_code}")
                return False
        except Exception as e:
            print(f"Error downloading {region}: {e}")
            return False

# Example usage
if __name__ == "__main__":
    downloader = AGWAADownloader("Malawi")
    downloader.download_geotiff("SouthernRegion", "data/malawi_southern.tif")