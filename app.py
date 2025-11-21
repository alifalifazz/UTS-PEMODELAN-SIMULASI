from flask import Flask, render_template, request
import pandas as pd
import os
import numpy as np

app = Flask(__name__)

SIM_IMAGE_PATH = "static/Simulasi Dynamic System Berbasis Pola Nyata Dataset – 60 Hari.png"

def normalize_cols(df):
    df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")
    return df

def compute_stats_from_df(df):
    df = normalize_cols(df)
    def find(cands):
        for c in cands:
            if c in df.columns:
                return c
        return None

    bcol = find(['bathroom_liters','bathroom_ltr','bathroom'])
    kcol = find(['kitchen_liters','kitchen_ltr','kitchen'])
    lcol = find(['laundry_liters','laundry_ltr','laundry'])
    gcol = find(['gardening_liters','garden_liters','garden','gardening'])
    tcol = find(['total_liters','total_ltr','total','total_consumption'])

    for c in [bcol,kcol,lcol,gcol,tcol]:
        if c is not None:
            df[c] = pd.to_numeric(df[c], errors='coerce').fillna(0)

    if tcol is None:
        comps = [c for c in [bcol,kcol,lcol,gcol] if c is not None]
        if comps:
            df['total_consumption'] = df[comps].sum(axis=1)
            tcol = 'total_consumption'
        else:
            nums = df.select_dtypes(include=np.number).columns.tolist()
            if nums:
                df['total_consumption'] = df[nums[0]]
                tcol = 'total_consumption'
            else:
                raise ValueError("Dataset tidak berisi kolom numerik yang bisa dipakai.")

    stats = {
        'rows': len(df),
        'columns': len(df.columns),
        'avg_total': round(df[tcol].mean(),2),
        'avg_bathroom': round(df[bcol].mean(),2) if bcol else 0.0,
        'avg_kitchen': round(df[kcol].mean(),2) if kcol else 0.0,
        'avg_laundry': round(df[lcol].mean(),2) if lcol else 0.0,
        'avg_garden': round(df[gcol].mean(),2) if gcol else 0.0
    }
    return stats

def compute_simulation_metrics(bathroom, kitchen, laundry, garden):
    baseline_avg = bathroom + kitchen + laundry + garden
    scenario_avg = (bathroom * 0.9) + kitchen + (laundry * 0.8) + garden
    reduction_abs = round(baseline_avg - scenario_avg, 2)
    reduction_pct = round((reduction_abs / baseline_avg * 100) if baseline_avg != 0 else 0, 2)
    scenario_monthly = round(scenario_avg * 30, 2)
    scenario_yearly = round(scenario_avg * 365, 2)

    return {
        'baseline_avg': round(baseline_avg, 2),
        'scenario_avg': round(scenario_avg, 2),
        'reduction_abs': reduction_abs,
        'reduction_pct': reduction_pct,
        'scenario_monthly': scenario_monthly,
        'scenario_yearly': scenario_yearly
    }

@app.route("/", methods=["GET","POST"])
def index():
    results = {}
    source_info = None

    if request.method == "POST":
        action = request.form.get("action")

        if action == "upload":
            file = request.files.get("file")
            if file and file.filename != "":
                df = pd.read_csv(file)
                stats = compute_stats_from_df(df)
                # menghitung simulasi dari rata-rata statistik
                results = compute_simulation_metrics(
                    stats['avg_bathroom'], stats['avg_kitchen'],
                    stats['avg_laundry'], stats['avg_garden']
                )
                source_info = f"Uploaded file: {file.filename}"
            else:
                # tidak ada file
                source_info = "No file uploaded."

        elif action == "manual":
            # membaca input numerik manual default 0.0
            try:
                bathroom = float(request.form.get("bathroom") or 0.0)
                kitchen  = float(request.form.get("kitchen")  or 0.0)
                laundry  = float(request.form.get("laundry")  or 0.0)
                garden   = float(request.form.get("garden")   or 0.0)
            except ValueError:
                bathroom = kitchen = laundry = garden = 0.0

            results = compute_simulation_metrics(bathroom, kitchen, laundry, garden)
            stats = {
                'rows': 0, 'columns': 0,
                'avg_total': round(bathroom + kitchen + laundry + garden,2),
                'avg_bathroom': round(bathroom,2),
                'avg_kitchen': round(kitchen,2),
                'avg_laundry': round(laundry,2),
                'avg_garden': round(garden,2)
            }
            source_info = "Manual input"

        context_stats = stats if 'stats' in locals() else {
            'rows': 0, 'columns': 0,
            'avg_total': 0.0, 'avg_bathroom':0.0,'avg_kitchen':0.0,'avg_laundry':0.0,'avg_garden':0.0
        }

        return render_template("index.html",
                               file_uploaded=(action == 'upload'),
                               manual_run=(action == 'manual'),
                               stats=context_stats,
                               results=results,
                               sim_image_url=SIM_IMAGE_PATH,
                               source_info=source_info)

    # GET
    return render_template("index.html",
                           file_uploaded=False,
                           manual_run=False,
                           stats=None,
                           results=None,
                           sim_image_url=SIM_IMAGE_PATH,
                           source_info=None)

if __name__ == "__main__":
    app.run(debug=True)
