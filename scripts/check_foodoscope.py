"""Run on the campus network to validate the official contracts using the issued key."""
import argparse
import sys

from backend import config  # Load the local .env.
from backend.services.culinary import compounds, normalize_recipes
from backend.services.foodoscope_client import Foodoscope, FoodoscopeError

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="Exercise all six Starter Guide GET requests")
    parser.add_argument("--cocktail", action="store_true", help="Also test verified 18+ CocktailDB")
    args = parser.parse_args()
    client = Foodoscope()
    tests = [("Recipe of the day", lambda: client.recipes("daily"), normalize_recipes)]
    if args.all:
        tests.extend([
            ("Title / paneer", lambda: client.recipes("title", query="paneer"), normalize_recipes),
            ("Diet / vegan", lambda: client.recipes("diet", query="vegan"), normalize_recipes),
            ("Calories / 200–500", lambda: client.recipes("calories"), normalize_recipes),
            ("Pairing / mango", lambda: client.pair("mango"), lambda result: result["data"]),
            ("Molecules / sweet-like", lambda: client.molecules("sweet-like"), compounds),
        ])
    if args.cocktail:
        tests.append(("CocktailDB myBar", lambda: client.my_bar(["vodka", "lime juice", "triple sec"]), lambda result: result["data"]["payload"]))
    errors = 0
    for name, request, decode in tests:
        try:
            result = request()
            entries = decode(result)
            print(f"{name}  HTTP {result['status']}  {result['cache']}  {result['fetchedAt']}  decoded entries/keys: {len(entries)}")
        except (FoodoscopeError, ValueError, TypeError, KeyError) as exc:
            print(f"{name}  {str(exc) if isinstance(exc, FoodoscopeError) else 'Unexpected response shape'}")
            errors += 1
    return bool(errors)

if __name__ == "__main__":
    sys.exit(main())
