#!/usr/bin/env python3
"""
run_multiple.py
Run the pipeline for multiple IA collections.
"""
import os, subprocess, shutil, argparse

COLLECTIONS = [
    "video-home-system",
    "vhsvault",
    "old.movies.greek.subs",
    "CopsVHSTapes",
    "vhstvshows",
    "television",
    "SciFi_Horror",
    "Comedy_Films",
    "feature_films_unsorted"
]

def run_pipeline(collection, experimental=False):
    print(f"\n=== Running for {collection} ===")
    # Update config
    with open("config.py", "r") as f:
        config = f.read()
    config = config.replace('COLLECTION = "video-home-system"', f'COLLECTION = "{collection}"')
    with open("config.py", "w") as f:
        f.write(config)
    
    # Run steps
    subprocess.run(["python", "fetch_ia.py"], check=True)
    cmd = ["python", "matcher.py"]
    if experimental:
        cmd.append("--experimental")
    subprocess.run(cmd, check=True)
    subprocess.run(["python", "fetch_files.py"], check=True)
    
    # Backup the output
    out_file = f"data/ia_files/accepted_with_files_{collection}.json"
    if os.path.exists("data/ia_files/accepted_with_files.json"):
        shutil.copy("data/ia_files/accepted_with_files.json", out_file)
        print(f"Saved to {out_file}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run pipeline for multiple collections with optional experimental mode.")
    parser.add_argument("--experimental", action="store_true", help="Allow items with unknown licenses.")
    args = parser.parse_args()
    for coll in COLLECTIONS:
        try:
            run_pipeline(coll, experimental=args.experimental)
        except Exception as e:
            print(f"Error with {coll}: {e}")
            continue