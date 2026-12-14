import argparse
import json
import os
from pathlib import Path
from typing import Dict, Union


PRODUCTS_FILE = Path(__file__).with_name("products.json")
MODEL = "gemini-3.8-flash"
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
API_KEY_ENV_VAR = "GEMINI_API_KEY"
TOOL_NAME = "lookup_product_price"

ToolResult = Dict[str, Union[bool, str, int, float]]

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": TOOL_NAME,
            "description": "Look up a product's price in the local product catalog.",
            "parameters": {
                "type": "object",
                "properties": {
                    "product_name": {
                        "type": "string",
                        "description": "The exact or commonly used product name.",
                    }
                },
                "required": ["product_name"],
            },
        },
    }
]


class CatalogError(Exception):
    """Raised when the local product catalog cannot be read."""


def lookup_product_price(product_name: str) -> ToolResult:
    """Return a product's price, matching names without case sensitivity."""
    try:
        with PRODUCTS_FILE.open(encoding="utf-8") as products_file:
            products = json.load(products_file)
    except (OSError, json.JSONDecodeError) as error:
        raise CatalogError(f"Unable to read product catalog: {error}") from error

    if not isinstance(products, list):
        raise CatalogError("The product catalog must contain a JSON list.")

    normalized_name = product_name.strip().casefold()
    for product in products:
        if (
            not isinstance(product, dict)
            or not isinstance(product.get("name"), str)
            or not isinstance(product.get("currency"), str)
            or not isinstance(product.get("price"), (int, float))
            or isinstance(product.get("price"), bool)
        ):
            raise CatalogError(
                "Each catalog entry must have a string name and currency, "
                "and a numeric price."
            )
        if product["name"].casefold() == normalized_name:
            return {
                "found": True,
                "name": product["name"],
                "price": product["price"],
                "currency": product["currency"],
            }

    return {"found": False, "message": "Product not found in the local catalog."}


def ask_assistant(question: str) -> str:
    """Ask the model a question and execute any requested catalog lookup."""
    api_key = os.environ.get(API_KEY_ENV_VAR)
    if not api_key:
        raise RuntimeError(
            "Set the GEMINI_API_KEY environment variable first. "
            "Create a key in Google AI Studio."
        )

    try:
        from openai import OpenAI, OpenAIError
    except ImportError as error:
        raise RuntimeError(
            "OpenAI SDK is missing. Install it with: python -m pip install -r requirements.txt"
        ) from error

    client = OpenAI(api_key=api_key, base_url=GEMINI_BASE_URL)
    messages = [
        {
            "role": "system",
            "content": (
                "Answer product price questions using the lookup_product_price "
                "tool. Do not guess prices. If a product is not found, say so."
            ),
        },
        {"role": "user", "content": question},
    ]

    try:
        while True:
            response = client.chat.completions.create(
                model=MODEL,
                messages=messages,
                tools=TOOLS,
                tool_choice="auto",
            )
            assistant_message = response.choices[0].message
            messages.append(assistant_message)

            if not assistant_message.tool_calls:
                return assistant_message.content or ""

            for tool_call in assistant_message.tool_calls:
                if tool_call.function.name != TOOL_NAME:
                    raise RuntimeError(
                        f"Unexpected tool requested: {tool_call.function.name}"
                    )

                arguments = json.loads(tool_call.function.arguments)
                product_name = arguments.get("product_name")
                if not isinstance(product_name, str):
                    raise RuntimeError(
                        "The model returned invalid arguments for the product lookup."
                    )
                result = lookup_product_price(product_name)
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": json.dumps(result),
                    }
                )
    except OpenAIError as error:
        message = f"Gemini API request failed: {error}"
        details = getattr(error, "body", None)
        if details is None:
            response = getattr(error, "response", None)
            if response is not None:
                details = response.text
        if details:
            message += f"\nResponse details: {details}"
        request_id = getattr(error, "request_id", None)
        if request_id:
            message += f"\nRequest ID: {request_id}"
        raise RuntimeError(message) from error


def main() -> int:
    parser = argparse.ArgumentParser(description="Answer questions about product prices.")
    parser.add_argument("question", nargs="+", help="A question about a product price.")
    args = parser.parse_args()

    try:
        print(ask_assistant(" ".join(args.question)))
    except (CatalogError, RuntimeError) as error:
        parser.exit(status=1, message=f"Error: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
