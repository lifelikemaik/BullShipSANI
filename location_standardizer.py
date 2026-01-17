"""
Location Standardization Module

Provides reliable parsing and standardization of location strings for freight quotes.
Uses LLM-driven intelligent parsing with fallback to a comprehensive alias database.

Usage:
    from location_standardizer import standardize_location, LocationStandardizer

    # Simple function call (uses default model)
    location = await standardize_location("HCMC")
    # Returns: Location(raw="HCMC", normalized="Ho Chi Minh City", code="SGN", country="Vietnam")

    # Or use the standardizer class for more control
    standardizer = LocationStandardizer(model="openai:gpt-4o-mini")
    location = await standardizer.standardize("Saigon")
"""

from __future__ import annotations

import re
from typing import Optional

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from pydantic_ai import Agent

from models import Location

load_dotenv()


# ============== Location Database ==============

# Comprehensive mapping of location aliases to canonical names
# Format: alias -> (canonical_name, code, country)
LOCATION_DATABASE: dict[str, tuple[str, str, str]] = {
    # Vietnam
    "hcmc": ("Ho Chi Minh City", "SGN", "Vietnam"),
    "saigon": ("Ho Chi Minh City", "SGN", "Vietnam"),
    "sgn": ("Ho Chi Minh City", "SGN", "Vietnam"),
    "ho chi minh": ("Ho Chi Minh City", "SGN", "Vietnam"),
    "ho chi minh city": ("Ho Chi Minh City", "SGN", "Vietnam"),
    "hanoi": ("Hanoi", "HAN", "Vietnam"),
    "han": ("Hanoi", "HAN", "Vietnam"),
    "hai phong": ("Hai Phong", "HPH", "Vietnam"),
    "haiphong": ("Hai Phong", "HPH", "Vietnam"),
    "da nang": ("Da Nang", "DAD", "Vietnam"),
    "danang": ("Da Nang", "DAD", "Vietnam"),

    # China
    "shanghai": ("Shanghai", "SHA", "China"),
    "sha": ("Shanghai", "SHA", "China"),
    "pvg": ("Shanghai", "PVG", "China"),
    "shenzhen": ("Shenzhen", "SZX", "China"),
    "szx": ("Shenzhen", "SZX", "China"),
    "guangzhou": ("Guangzhou", "CAN", "China"),
    "canton": ("Guangzhou", "CAN", "China"),
    "can": ("Guangzhou", "CAN", "China"),
    "beijing": ("Beijing", "PEK", "China"),
    "pek": ("Beijing", "PEK", "China"),
    "hong kong": ("Hong Kong", "HKG", "Hong Kong"),
    "hongkong": ("Hong Kong", "HKG", "Hong Kong"),
    "hkg": ("Hong Kong", "HKG", "Hong Kong"),
    "hk": ("Hong Kong", "HKG", "Hong Kong"),
    "qingdao": ("Qingdao", "TAO", "China"),
    "tao": ("Qingdao", "TAO", "China"),
    "ningbo": ("Ningbo", "NGB", "China"),
    "ngb": ("Ningbo", "NGB", "China"),
    "tianjin": ("Tianjin", "TSN", "China"),
    "tsn": ("Tianjin", "TSN", "China"),
    "xiamen": ("Xiamen", "XMN", "China"),
    "xmn": ("Xiamen", "XMN", "China"),
    "dalian": ("Dalian", "DLC", "China"),
    "dlc": ("Dalian", "DLC", "China"),

    # Japan
    "tokyo": ("Tokyo", "TYO", "Japan"),
    "tyo": ("Tokyo", "TYO", "Japan"),
    "nrt": ("Tokyo", "NRT", "Japan"),
    "narita": ("Tokyo", "NRT", "Japan"),
    "hnd": ("Tokyo", "HND", "Japan"),
    "haneda": ("Tokyo", "HND", "Japan"),
    "yokohama": ("Yokohama", "YOK", "Japan"),
    "osaka": ("Osaka", "OSA", "Japan"),
    "osa": ("Osaka", "OSA", "Japan"),
    "kix": ("Osaka", "KIX", "Japan"),
    "kobe": ("Kobe", "UKB", "Japan"),
    "nagoya": ("Nagoya", "NGO", "Japan"),
    "ngo": ("Nagoya", "NGO", "Japan"),

    # South Korea
    "busan": ("Busan", "PUS", "South Korea"),
    "pusan": ("Busan", "PUS", "South Korea"),
    "pus": ("Busan", "PUS", "South Korea"),
    "seoul": ("Seoul", "ICN", "South Korea"),
    "icn": ("Seoul", "ICN", "South Korea"),
    "incheon": ("Seoul", "ICN", "South Korea"),

    # Singapore
    "singapore": ("Singapore", "SIN", "Singapore"),
    "sin": ("Singapore", "SIN", "Singapore"),
    "sg": ("Singapore", "SIN", "Singapore"),

    # Taiwan
    "taipei": ("Taipei", "TPE", "Taiwan"),
    "tpe": ("Taipei", "TPE", "Taiwan"),
    "kaohsiung": ("Kaohsiung", "KHH", "Taiwan"),
    "khh": ("Kaohsiung", "KHH", "Taiwan"),

    # Thailand
    "bangkok": ("Bangkok", "BKK", "Thailand"),
    "bkk": ("Bangkok", "BKK", "Thailand"),
    "laem chabang": ("Laem Chabang", "LCB", "Thailand"),

    # Malaysia
    "kuala lumpur": ("Kuala Lumpur", "KUL", "Malaysia"),
    "kl": ("Kuala Lumpur", "KUL", "Malaysia"),
    "kul": ("Kuala Lumpur", "KUL", "Malaysia"),
    "port klang": ("Port Klang", "PKG", "Malaysia"),
    "penang": ("Penang", "PEN", "Malaysia"),

    # Indonesia
    "jakarta": ("Jakarta", "JKT", "Indonesia"),
    "jkt": ("Jakarta", "JKT", "Indonesia"),
    "cgk": ("Jakarta", "CGK", "Indonesia"),
    "surabaya": ("Surabaya", "SUB", "Indonesia"),

    # Philippines
    "manila": ("Manila", "MNL", "Philippines"),
    "mnl": ("Manila", "MNL", "Philippines"),

    # India
    "mumbai": ("Mumbai", "BOM", "India"),
    "bombay": ("Mumbai", "BOM", "India"),
    "bom": ("Mumbai", "BOM", "India"),
    "delhi": ("Delhi", "DEL", "India"),
    "new delhi": ("Delhi", "DEL", "India"),
    "del": ("Delhi", "DEL", "India"),
    "chennai": ("Chennai", "MAA", "India"),
    "madras": ("Chennai", "MAA", "India"),
    "maa": ("Chennai", "MAA", "India"),
    "kolkata": ("Kolkata", "CCU", "India"),
    "calcutta": ("Kolkata", "CCU", "India"),
    "ccu": ("Kolkata", "CCU", "India"),
    "nhava sheva": ("Nhava Sheva", "NSA", "India"),
    "jnpt": ("Nhava Sheva", "NSA", "India"),

    # UAE
    "dubai": ("Dubai", "DXB", "UAE"),
    "dxb": ("Dubai", "DXB", "UAE"),
    "jebel ali": ("Jebel Ali", "JEA", "UAE"),
    "abu dhabi": ("Abu Dhabi", "AUH", "UAE"),
    "auh": ("Abu Dhabi", "AUH", "UAE"),

    # Europe - Netherlands
    "rotterdam": ("Rotterdam", "RTM", "Netherlands"),
    "rtm": ("Rotterdam", "RTM", "Netherlands"),
    "amsterdam": ("Amsterdam", "AMS", "Netherlands"),
    "ams": ("Amsterdam", "AMS", "Netherlands"),

    # Europe - Germany
    "hamburg": ("Hamburg", "HAM", "Germany"),
    "ham": ("Hamburg", "HAM", "Germany"),
    "frankfurt": ("Frankfurt", "FRA", "Germany"),
    "fra": ("Frankfurt", "FRA", "Germany"),
    "munich": ("Munich", "MUC", "Germany"),
    "muc": ("Munich", "MUC", "Germany"),
    "bremerhaven": ("Bremerhaven", "BRV", "Germany"),
    "brv": ("Bremerhaven", "BRV", "Germany"),

    # Europe - Belgium
    "antwerp": ("Antwerp", "ANR", "Belgium"),
    "anr": ("Antwerp", "ANR", "Belgium"),
    "brussels": ("Brussels", "BRU", "Belgium"),
    "bru": ("Brussels", "BRU", "Belgium"),

    # Europe - UK
    "london": ("London", "LON", "United Kingdom"),
    "lon": ("London", "LON", "United Kingdom"),
    "lhr": ("London", "LHR", "United Kingdom"),
    "heathrow": ("London", "LHR", "United Kingdom"),
    "lgw": ("London", "LGW", "United Kingdom"),
    "gatwick": ("London", "LGW", "United Kingdom"),
    "felixstowe": ("Felixstowe", "FXT", "United Kingdom"),
    "southampton": ("Southampton", "SOU", "United Kingdom"),

    # Europe - France
    "paris": ("Paris", "PAR", "France"),
    "par": ("Paris", "PAR", "France"),
    "cdg": ("Paris", "CDG", "France"),
    "le havre": ("Le Havre", "LEH", "France"),
    "marseille": ("Marseille", "MRS", "France"),

    # Europe - Spain
    "barcelona": ("Barcelona", "BCN", "Spain"),
    "bcn": ("Barcelona", "BCN", "Spain"),
    "madrid": ("Madrid", "MAD", "Spain"),
    "valencia": ("Valencia", "VLC", "Spain"),
    "algeciras": ("Algeciras", "AGS", "Spain"),

    # Europe - Italy
    "genoa": ("Genoa", "GOA", "Italy"),
    "genova": ("Genoa", "GOA", "Italy"),
    "milan": ("Milan", "MXP", "Italy"),
    "mxp": ("Milan", "MXP", "Italy"),
    "rome": ("Rome", "FCO", "Italy"),
    "fco": ("Rome", "FCO", "Italy"),
    "la spezia": ("La Spezia", "LSP", "Italy"),

    # Europe - Greece
    "piraeus": ("Piraeus", "PIR", "Greece"),
    "athens": ("Athens", "ATH", "Greece"),

    # USA - West Coast
    "los angeles": ("Los Angeles", "LAX", "USA"),
    "la": ("Los Angeles", "LAX", "USA"),
    "lax": ("Los Angeles", "LAX", "USA"),
    "long beach": ("Long Beach", "LGB", "USA"),
    "lgb": ("Long Beach", "LGB", "USA"),
    "san francisco": ("San Francisco", "SFO", "USA"),
    "sf": ("San Francisco", "SFO", "USA"),
    "sfo": ("San Francisco", "SFO", "USA"),
    "oakland": ("Oakland", "OAK", "USA"),
    "oak": ("Oakland", "OAK", "USA"),
    "seattle": ("Seattle", "SEA", "USA"),
    "sea": ("Seattle", "SEA", "USA"),
    "tacoma": ("Tacoma", "SEA", "USA"),
    "portland": ("Portland", "PDX", "USA"),
    "pdx": ("Portland", "PDX", "USA"),
    "san diego": ("San Diego", "SAN", "USA"),

    # USA - East Coast
    "new york": ("New York", "JFK", "USA"),
    "ny": ("New York", "JFK", "USA"),
    "nyc": ("New York", "JFK", "USA"),
    "jfk": ("New York", "JFK", "USA"),
    "newark": ("Newark", "EWR", "USA"),
    "ewr": ("Newark", "EWR", "USA"),
    "boston": ("Boston", "BOS", "USA"),
    "bos": ("Boston", "BOS", "USA"),
    "miami": ("Miami", "MIA", "USA"),
    "mia": ("Miami", "MIA", "USA"),
    "savannah": ("Savannah", "SAV", "USA"),
    "sav": ("Savannah", "SAV", "USA"),
    "charleston": ("Charleston", "CHS", "USA"),
    "norfolk": ("Norfolk", "ORF", "USA"),
    "baltimore": ("Baltimore", "BWI", "USA"),
    "philadelphia": ("Philadelphia", "PHL", "USA"),

    # USA - Gulf Coast
    "houston": ("Houston", "IAH", "USA"),
    "iah": ("Houston", "IAH", "USA"),
    "new orleans": ("New Orleans", "MSY", "USA"),
    "msy": ("New Orleans", "MSY", "USA"),

    # USA - Inland
    "chicago": ("Chicago", "ORD", "USA"),
    "ord": ("Chicago", "ORD", "USA"),
    "dallas": ("Dallas", "DFW", "USA"),
    "dfw": ("Dallas", "DFW", "USA"),
    "atlanta": ("Atlanta", "ATL", "USA"),
    "atl": ("Atlanta", "ATL", "USA"),
    "memphis": ("Memphis", "MEM", "USA"),
    "mem": ("Memphis", "MEM", "USA"),
    "denver": ("Denver", "DEN", "USA"),
    "den": ("Denver", "DEN", "USA"),

    # Canada
    "vancouver": ("Vancouver", "YVR", "Canada"),
    "yvr": ("Vancouver", "YVR", "Canada"),
    "toronto": ("Toronto", "YYZ", "Canada"),
    "yyz": ("Toronto", "YYZ", "Canada"),
    "montreal": ("Montreal", "YUL", "Canada"),
    "yul": ("Montreal", "YUL", "Canada"),

    # Mexico
    "mexico city": ("Mexico City", "MEX", "Mexico"),
    "mex": ("Mexico City", "MEX", "Mexico"),
    "manzanillo": ("Manzanillo", "ZLO", "Mexico"),
    "lazaro cardenas": ("Lazaro Cardenas", "LZC", "Mexico"),

    # Brazil
    "santos": ("Santos", "SSZ", "Brazil"),
    "sao paulo": ("Sao Paulo", "GRU", "Brazil"),
    "gru": ("Sao Paulo", "GRU", "Brazil"),
    "rio de janeiro": ("Rio de Janeiro", "GIG", "Brazil"),
    "rio": ("Rio de Janeiro", "GIG", "Brazil"),

    # Australia
    "sydney": ("Sydney", "SYD", "Australia"),
    "syd": ("Sydney", "SYD", "Australia"),
    "melbourne": ("Melbourne", "MEL", "Australia"),
    "mel": ("Melbourne", "MEL", "Australia"),
    "brisbane": ("Brisbane", "BNE", "Australia"),
    "bne": ("Brisbane", "BNE", "Australia"),
    "perth": ("Perth", "PER", "Australia"),
    "fremantle": ("Fremantle", "FRE", "Australia"),

    # New Zealand
    "auckland": ("Auckland", "AKL", "New Zealand"),
    "akl": ("Auckland", "AKL", "New Zealand"),

    # South Africa
    "durban": ("Durban", "DUR", "South Africa"),
    "cape town": ("Cape Town", "CPT", "South Africa"),
    "johannesburg": ("Johannesburg", "JNB", "South Africa"),
    "jnb": ("Johannesburg", "JNB", "South Africa"),

    # Egypt
    "cairo": ("Cairo", "CAI", "Egypt"),
    "port said": ("Port Said", "PSD", "Egypt"),
    "alexandria": ("Alexandria", "ALY", "Egypt"),

    # Turkey
    "istanbul": ("Istanbul", "IST", "Turkey"),
    "ist": ("Istanbul", "IST", "Turkey"),
    "mersin": ("Mersin", "MER", "Turkey"),
    "izmir": ("Izmir", "IZM", "Turkey"),

    # Russia
    "moscow": ("Moscow", "SVO", "Russia"),
    "svo": ("Moscow", "SVO", "Russia"),
    "st petersburg": ("St. Petersburg", "LED", "Russia"),
    "vladivostok": ("Vladivostok", "VVO", "Russia"),

    # Poland
    "gdansk": ("Gdansk", "GDN", "Poland"),
    "gdynia": ("Gdynia", "GDY", "Poland"),
    "warsaw": ("Warsaw", "WAW", "Poland"),

    # Sweden
    "gothenburg": ("Gothenburg", "GOT", "Sweden"),
    "stockholm": ("Stockholm", "ARN", "Sweden"),

    # Norway
    "oslo": ("Oslo", "OSL", "Norway"),

    # Denmark
    "copenhagen": ("Copenhagen", "CPH", "Denmark"),

    # Finland
    "helsinki": ("Helsinki", "HEL", "Finland"),

    # Israel
    "haifa": ("Haifa", "HFA", "Israel"),
    "tel aviv": ("Tel Aviv", "TLV", "Israel"),
    "ashdod": ("Ashdod", "ASH", "Israel"),

    # Saudi Arabia
    "jeddah": ("Jeddah", "JED", "Saudi Arabia"),
    "riyadh": ("Riyadh", "RUH", "Saudi Arabia"),
    "dammam": ("Dammam", "DMM", "Saudi Arabia"),

    # Pakistan
    "karachi": ("Karachi", "KHI", "Pakistan"),

    # Bangladesh
    "chittagong": ("Chittagong", "CGP", "Bangladesh"),
    "dhaka": ("Dhaka", "DAC", "Bangladesh"),

    # Sri Lanka
    "colombo": ("Colombo", "CMB", "Sri Lanka"),

    # Myanmar
    "yangon": ("Yangon", "RGN", "Myanmar"),
    "rangoon": ("Yangon", "RGN", "Myanmar"),

    # Cambodia
    "phnom penh": ("Phnom Penh", "PNH", "Cambodia"),
    "sihanoukville": ("Sihanoukville", "KOS", "Cambodia"),

    # Oman
    "muscat": ("Muscat", "MCT", "Oman"),
    "salalah": ("Salalah", "SLL", "Oman"),

    # Morocco
    "tangier": ("Tangier", "TNG", "Morocco"),
    "casablanca": ("Casablanca", "CMN", "Morocco"),

    # Nigeria
    "lagos": ("Lagos", "LOS", "Nigeria"),

    # Kenya
    "mombasa": ("Mombasa", "MBA", "Kenya"),
    "nairobi": ("Nairobi", "NBO", "Kenya"),

    # Argentina
    "buenos aires": ("Buenos Aires", "EZE", "Argentina"),

    # Chile
    "santiago": ("Santiago", "SCL", "Chile"),
    "valparaiso": ("Valparaiso", "SAI", "Chile"),
    "san antonio": ("San Antonio", "SAI", "Chile"),

    # Peru
    "lima": ("Lima", "LIM", "Peru"),
    "callao": ("Callao", "CLL", "Peru"),

    # Colombia
    "bogota": ("Bogota", "BOG", "Colombia"),
    "cartagena": ("Cartagena", "CTG", "Colombia"),
    "buenaventura": ("Buenaventura", "BUN", "Colombia"),

    # Panama
    "panama city": ("Panama City", "PTY", "Panama"),
    "colon": ("Colon", "CTD", "Panama"),
    "balboa": ("Balboa", "BLB", "Panama"),
}


# ============== LLM Response Model ==============


class StandardizedLocationResponse(BaseModel):
    """Structured response from the LLM for location standardization."""

    normalized_name: str = Field(
        ...,
        description="The canonical, standardized name of the location (e.g., 'Ho Chi Minh City', 'Los Angeles')"
    )
    port_code: Optional[str] = Field(
        default=None,
        description="The IATA/ICAO airport code or UN/LOCODE port code if applicable (e.g., 'SGN', 'LAX')"
    )
    country: Optional[str] = Field(
        default=None,
        description="The country where this location is situated"
    )
    is_ambiguous: bool = Field(
        default=False,
        description="True if the input could refer to multiple locations and needs human clarification"
    )
    confidence: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Confidence score from 0 to 1 for this standardization"
    )
    notes: Optional[str] = Field(
        default=None,
        description="Any additional notes about the location or potential ambiguities"
    )


# ============== Location Standardizer ==============


class LocationStandardizer:
    """
    Standardizes location strings to canonical Location objects.

    Uses an LLM for intelligent parsing with fallback to a local alias database.
    """

    def __init__(
        self,
        model: str = "openai:gpt-4o-mini",
        use_llm: bool = True,
    ):
        """
        Initialize the location standardizer.

        Args:
            model: The LLM model to use (e.g., 'openai:gpt-4o-mini', 'anthropic:claude-3-haiku')
            use_llm: Whether to use LLM for standardization. If False, only uses local database.
        """
        self.model = model
        self.use_llm = use_llm
        self._agent: Optional[Agent[None, StandardizedLocationResponse]] = None

    def _get_agent(self) -> Agent[None, StandardizedLocationResponse]:
        """Lazily initialize the LLM agent."""
        if self._agent is None:
            self._agent = Agent(
                model=self.model,
                result_type=StandardizedLocationResponse,
                system_prompt="""You are a freight logistics expert specializing in port and airport location identification.

Your task is to standardize location strings from shipping/freight requests into canonical forms.

Guidelines:
1. NORMALIZE to the standard city/port name (e.g., "HCMC" → "Ho Chi Minh City", "Saigon" → "Ho Chi Minh City")
2. EXTRACT the relevant port/airport code if known (IATA codes for airports, common port codes)
3. IDENTIFY the country
4. FLAG as ambiguous if the input could reasonably refer to multiple distinct locations
   - Example: "San Antonio" could be in Texas (USA), Chile, or Philippines
   - Example: "Portland" could be Oregon or Maine
5. Be context-aware for freight/shipping:
   - "LA" in shipping context typically means Los Angeles
   - "Long Beach" in shipping context refers to Long Beach, California (major port)

Common abbreviations in freight:
- HCMC, Saigon, SGN → Ho Chi Minh City, Vietnam
- HK, HKG → Hong Kong
- SG, SIN → Singapore
- LA, LAX → Los Angeles
- NY, NYC, JFK → New York
- LHR, LON → London
- FRA → Frankfurt
- AMS → Amsterdam
- RTM → Rotterdam
- HAM → Hamburg

For port codes, prefer UN/LOCODE or common industry codes.
For airport codes, use IATA codes.

If the location is too vague (e.g., just a country name like "China" without a city), set is_ambiguous=True
and provide guidance in the notes field.""",
            )
        return self._agent

    def _lookup_database(self, raw: str) -> Optional[Location]:
        """
        Look up a location in the local database.

        Returns None if not found.
        """
        # Clean and normalize the input
        cleaned = raw.lower().strip()
        # Remove codes in parentheses like "Shanghai (SHA)"
        cleaned = re.sub(r'\s*\([^)]+\)', '', cleaned).strip()

        if cleaned in LOCATION_DATABASE:
            canonical, code, country = LOCATION_DATABASE[cleaned]
            return Location(
                raw=raw,
                normalized=canonical,
                code=code,
                country=country,
                is_ambiguous=False,
            )
        return None

    async def standardize(self, raw_location: str) -> Location:
        """
        Standardize a raw location string to a Location object.

        Args:
            raw_location: The unsanitized location string (e.g., "HCMC", "Saigon", "Ho Chi Minh*")

        Returns:
            A Location object with normalized name, code, country, and ambiguity flag.
        """
        raw = raw_location.strip()

        if not raw:
            return Location(
                raw=raw_location,
                normalized=None,
                is_ambiguous=True,
            )

        # First, try the local database for fast lookup
        db_result = self._lookup_database(raw)
        if db_result is not None:
            return db_result

        # If LLM is disabled, return a basic Location with just the raw value
        if not self.use_llm:
            return Location(
                raw=raw_location,
                normalized=raw.title(),  # Basic title-case normalization
                is_ambiguous=True,  # Mark as ambiguous since we couldn't resolve it
            )

        # Use LLM for intelligent parsing
        agent = self._get_agent()
        result = await agent.run(
            f"Standardize this shipping/freight location: {raw}"
        )

        response = result.data

        return Location(
            raw=raw_location,
            normalized=response.normalized_name,
            code=response.port_code,
            country=response.country,
            is_ambiguous=response.is_ambiguous,
        )

    def standardize_sync(self, raw_location: str) -> Location:
        """
        Synchronous version of standardize.

        Note: This will only use the local database lookup, not the LLM.
        For LLM-based standardization, use the async `standardize` method.
        """
        raw = raw_location.strip()

        if not raw:
            return Location(
                raw=raw_location,
                normalized=None,
                is_ambiguous=True,
            )

        # Try the local database
        db_result = self._lookup_database(raw)
        if db_result is not None:
            return db_result

        # Return basic result without LLM
        return Location(
            raw=raw_location,
            normalized=raw.title(),
            is_ambiguous=True,
        )


# ============== Convenience Functions ==============


# Default standardizer instance
_default_standardizer: Optional[LocationStandardizer] = None


def get_default_standardizer() -> LocationStandardizer:
    """Get or create the default LocationStandardizer instance."""
    global _default_standardizer
    if _default_standardizer is None:
        _default_standardizer = LocationStandardizer()
    return _default_standardizer


async def standardize_location(
    raw_location: str,
    use_llm: bool = True,
) -> Location:
    """
    Standardize a raw location string to a Location object.

    This is a convenience function that uses the default standardizer.

    Args:
        raw_location: The unsanitized location string
        use_llm: Whether to use LLM for standardization (default True)

    Returns:
        A Location object with normalized name, code, country, and ambiguity flag.

    Example:
        >>> location = await standardize_location("HCMC")
        >>> print(location.normalized)  # "Ho Chi Minh City"
        >>> print(location.code)  # "SGN"
        >>> print(location.country)  # "Vietnam"
    """
    standardizer = get_default_standardizer()
    standardizer.use_llm = use_llm
    return await standardizer.standardize(raw_location)


def standardize_location_sync(raw_location: str) -> Location:
    """
    Synchronous standardization using only the local database.

    This is useful when you don't need LLM intelligence or are in a sync context.

    Args:
        raw_location: The unsanitized location string

    Returns:
        A Location object. Will have is_ambiguous=True if not found in database.
    """
    standardizer = get_default_standardizer()
    return standardizer.standardize_sync(raw_location)


# ============== Batch Processing ==============


async def standardize_locations(
    raw_locations: list[str],
    use_llm: bool = True,
) -> list[Location]:
    """
    Standardize multiple location strings.

    Args:
        raw_locations: List of unsanitized location strings
        use_llm: Whether to use LLM for standardization

    Returns:
        List of Location objects in the same order as input.
    """
    standardizer = get_default_standardizer()
    standardizer.use_llm = use_llm

    results = []
    for raw in raw_locations:
        location = await standardizer.standardize(raw)
        results.append(location)

    return results


# ============== Testing / CLI ==============


if __name__ == "__main__":
    import asyncio

    async def main():
        # Test cases
        test_locations = [
            "HCMC",
            "Saigon",
            "Ho Chi Minh City",
            "SGN",
            "LA",
            "Los Angeles",
            "Long Beach",
            "Rotterdam",
            "Shanghai",
            "HK",
            "Frankfurt",
            "FRA",
            "Tokyo",
            "NRT",
            "Narita",
            "Some Unknown Place",
            "China",  # Too vague - should be ambiguous
        ]

        print("=" * 60)
        print("Location Standardization Test")
        print("=" * 60)

        # First test sync (database only)
        print("\n--- Sync Mode (Database Only) ---\n")
        for raw in test_locations:
            location = standardize_location_sync(raw)
            status = "✓" if not location.is_ambiguous else "?"
            print(f"{status} '{raw}' → {location.normalized} [{location.code}] ({location.country})")

        # Then test async with LLM
        print("\n--- Async Mode (With LLM) ---\n")
        for raw in test_locations:
            location = await standardize_location(raw, use_llm=True)
            status = "✓" if not location.is_ambiguous else "?"
            print(f"{status} '{raw}' → {location.normalized} [{location.code}] ({location.country})")

    asyncio.run(main())
