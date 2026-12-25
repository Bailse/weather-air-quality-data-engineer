from pydantic import BaseModel , ConfigDict
from pathlib import Path
import csv , os 
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]

load_dotenv(PROJECT_ROOT / ".env")

# get database url to connect database
def get_database_url() -> str : 
    DATABASE_URL = os.getenv("DATABASE_URL")
    if DATABASE_URL is None or DATABASE_URL == "" : 
        raise ValueError("DATABASE_URL is not set")

    return DATABASE_URL


# Create class for params to call api with strict data type through pydantic
class Location(BaseModel) :

    model_config = ConfigDict(frozen = True)

    location_id : str
    city : str 
    country : str 
    country_code : str 
    region_group :str 
    latitude : float 
    longitude : float
    timezone : str

def load_locations() -> list[Location] : # load a csv file (base on country that we need to fetch data) return to the list of list type() location class
    locations:list[Location] = []

    csv_path = PROJECT_ROOT  / "config" / "locations.csv"

    with csv_path.open("r",encoding="utf-8" , newline= "") as file :

        reader = csv.DictReader(file)
        for row in reader :
            locations.append(Location.model_validate(row))

    return locations
