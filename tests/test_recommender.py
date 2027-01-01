
import pandas as pd

from engines.recommender import generate_recommendations


def test_missing_values_recommendation():

    df = pd.DataFrame({
        "Name": ["Ali", None, "Mona"]
    })

    recommendations = generate_recommendations(df)

    assert not recommendations.empty

    assert "Missing Values" in recommendations["Issue"].values


def test_duplicate_recommendation():

    df = pd.DataFrame({
        "Name": ["Ali", "Mona", "Ali"]
    })

    recommendations = generate_recommendations(df)

    assert "Duplicate Rows" in recommendations["Issue"].values
