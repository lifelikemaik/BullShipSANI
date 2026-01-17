from openai import OpenAI
from models import ShipmentRequest
import json
import os

# Initialize OpenAI client with API key (from environment variables)
key = os.getenv('OPENAI_API_KEY', '')
client = OpenAI(api_key=key) if key else None

def extract_shipment_request_from_email(
    *,
    email_str: str,
    prompt: str,
    model: str = "gpt-4.1-mini",
    ) -> ShipmentRequest:
    """
    Call the OpenAI API with the email content and return exactly ONE ShipmentRequest.
    The model must:
    """

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": email_str}
        ],
        response_format={"type": "json_object"},
    )

    # Parse the JSON response content into a ShipmentRequest object
    import json as _json
    response_json = _json.loads(response.choices[0].message.content)
    # Ensure 'mode' is lowercase in all routes
    if "routes" in response_json and isinstance(response_json["routes"], list):
        for route in response_json["routes"]:
            if "mode" in route and isinstance(route["mode"], str):
                route["mode"] = route["mode"].lower()
    shipment = ShipmentRequest(**response_json)

    return shipment


prompt = """You are a logistics data extraction assistant.

    Your task:
    - Read an email that describes one or more shipping requests.
    - Return exactly ONE ShipmentRequest object.

    You MUST:
    - Extract and fill these top-level fields as plain strings:
    - `sender`: the sender's email address as it appears in the email metadata or header.
    - `recipient`: the recipient's email address as it appears in the email metadata or header.
    - `subject`: the email subject line.
    - `body`: the full email body text.
    - Extract and fill the `routes` list according to the rules below.

    Do NOT invent email addresses or subject lines:
    - If a field is truly not available in the provided input, leave it empty or null
    according to the schema.
    - Prefer literal values from the email over inferred ones.

    Rules for routes:
    - Each element in `routes` is one shipping route.
    - The maximum number of routes is the maximum size allowed by the JSON schema.
    - If the email clearly mentions multiple routes (e.g. multiple destinations),
    create multiple Route entries. Otherwise, create one or zero as appropriate.

    Rules for origin and destination (Location):
    - For each route, set `origin` and `destination`.
    - `origin.raw` and `destination.raw` MUST be filled with the best literal text
    from the email that represents the place (city, port, airport, etc.).
    - `origin.country` and `destination.country` SHOULD be filled if the country
    can be reliably inferred from the email; otherwise leave them null.
    - Leave `normalized`, `code`, and `is_ambiguous` at their defaults
    (do NOT try to normalize or add codes yourself).

    Rules for mode (FreightMode):
    - Set 'mode' ONLY if the email clearly specifies it.
    - Use 'sea' for ocean/sea freight, FCL/LCL, container ships, etc. If 40ft or 20ft
    containers are mentioned, that is a strong signal for sea freight.
    - Use 'air' for air freight, air cargo, air shipment, etc.
    - If the mode is not clear, set `UNKNOWN`.

    Rules for cargo (Cargo):
    - Only set a field when the information is explicitly present or can be inferred
    with high confidence.
    - If container size is mentioned, map it as:
    - 20-foot containers → "20ft"
    - 40-foot containers → "40ft"
    - If a container quantity is mentioned, set `container_quantity` as an integer.
    - If weight is mentioned (for air), set `weight_kg` as a Decimal in kilograms.
    - If volume is mentioned (cbm, m3, cubic meters), set `volume_cbm` as a Decimal.
    - If a commodity or goods description is present, set `commodity` to a short text
    description (e.g. "electronics", "furniture").
    - If any of these are missing from the email, leave them null.

    General constraints:
    - Do NOT invent information that is not in the email.
    - If you are unsure, leave the corresponding field null.
    - Your output must strictly follow the JSON schema provided (the Pydantic model).
    - Return exactly one ShipmentRequest object.
    
    Make sure that the output for routes is of the following format: 
      "routes": [
        {
        "origin": {
            "raw": "Shanghai",
            "normalized": null,
            "code": null,
            "country": null,
            "is_ambiguous": false
        },
        "destination": {
            "raw": "Rotterdam",
            "normalized": null,
            "code": null,
            "country": null,
            "is_ambiguous": false
        },
        "mode": "sea",
        "cargo": {
            "container_size": "40ft",
            "container_quantity": 2,
            "weight_kg": null,
            "volume_cbm": null,
            "commodity": "Electronics"
        }
        }
    ],
    "status": "incomplete",
    "notes": []
    }
    ]
    """
    
def parse_raw_email(raw_email: str) -> dict:
    """Parse raw email text to extract From, To, Subject, and Body"""
    import email
    from email import policy
    
    # Parse the raw email
    msg = email.message_from_string(raw_email, policy=policy.default)
    
    # Extract basic fields
    sender = msg.get('From', '')
    recipient = msg.get('To', '')
    subject = msg.get('Subject', '')
    
    # Extract body - handle multipart and plain text
    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            if content_type == "text/plain":
                try:
                    body = part.get_payload(decode=True).decode('utf-8', errors='replace')
                    break
                except:
                    pass
    else:
        try:
            body = msg.get_payload(decode=True).decode('utf-8', errors='replace')
        except:
            body = str(msg.get_payload())
    
    return {
        "from": sender,
        "to": recipient,
        "subject": subject,
        "body": body.strip()
    }


def process_email_to_shipment(raw_email: str, api_key: str = None) -> ShipmentRequest:
    """
    Main function to process raw email content into a ShipmentRequest.
    
    Args:
        raw_email: Raw email text as received from POP3
        api_key: OpenAI API key (if None, uses the hardcoded one)
    
    Returns:
        ShipmentRequest object with parsed shipping data
    """
    # Parse the raw email
    email_data = parse_raw_email(raw_email)
    
    # Format for OpenAI
    email_content = (
        f"From: {email_data.get('from', '')}\n"
        f"To: {email_data.get('to', '')}\n"
        f"Subject: {email_data.get('subject', '')}\n"
        f"Body:\n{email_data.get('body', '')}"
    )
    
    # Extract shipment request using OpenAI
    if api_key:
        global client
        client = OpenAI(api_key=api_key)
    
    shipment_request = extract_shipment_request_from_email(
        email_str=email_content,
        prompt=prompt,
    )
    print(shipment_request.model_dump_json(indent=2))
    print(shipment_request.model_dump())
    
    return shipment_request