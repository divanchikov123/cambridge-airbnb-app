# Run with: streamlit run app.py
#
#[DEPLOY]
# Link: (paste your Streamlit Community Cloud link here)
#
# Files: the CSVs are in a data folder next to app.py and are read with relative paths
# (os.path.join), so the app runs on any computer and on Streamlit Cloud.
# Dependencies: requirements.txt lists streamlit and pandas; PyDeck comes with Streamlit.

"""
Name:       Daniel Ivanchikov
CS 230:     Section 5
Data:       Airbnb Listings and Reviews, Cambridge, MA (Inside Airbnb, September 2026)
            data/airbnb_camb_listings.csv and data/airbnb_camb_reviews.csv
URL:        (same link as in #[DEPLOY] above)

Description:
This app is for a parent visiting Cambridge for their child's graduation weekend. They want
a well-reviewed place within their budget and want to know the busiest months so they can
book early. The app answers three questions:
  1. Where are the <room type> listings under <budget> with at least <number> reviews? (map)
  2. How does the median price compare across <neighborhoods> for <room type>? (bar chart)
  3. When are <neighborhood> listings reviewed the most within <years>? (line chart)

LLM used:   Claude (Anthropic)
References: CS 230 lecture slides. For PyDeck I used the PyDeck docs (https://deckgl.readthedocs.io/).
"""

import os
import pandas as pd
import streamlit as st
import pydeck as pdk   # comes with Streamlit, so it does not need its own install

LISTINGS_PATH = os.path.join("data", "airbnb_camb_listings.csv")
REVIEWS_PATH = os.path.join("data", "airbnb_camb_reviews.csv")

#[DICT_DRIVEN]
# AUGMENT: AI's dictionary only held a map color for each room type. I added a chart color
# and a short note for a parent. Now this one dictionary gives the room type choices, the
# note shown under them, the map dot color, and the bar chart color.
ROOM_TYPES = {
    "Entire home/apt": {"map_color": [31, 119, 180], "chart_color": "#1f77b4",
                        "note": "The whole place to yourself. Best for a family."},
    "Private room": {"map_color": [255, 127, 14], "chart_color": "#ff7f0e",
                     "note": "Your own bedroom in someone's home. Usually cheapest."},
    "Hotel room": {"map_color": [44, 160, 44], "chart_color": "#2ca02c",
                   "note": "Only 5 listings in Cambridge, so choices are limited."},
}

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def load_listings():
    listings = pd.read_csv(LISTINGS_PATH)

    #[STR_CLEAN]
    # AUGMENT: AI only used .str.upper() on the license column. When I printed the unique
    # values I saw the same city permit typed many ways: "Str-254710", "STR 211716",
    # "Cambridge STR-23961". I added fillna, strip, and replace so they all match, then a
    # permit column (True/False) that the checkbox on page 1 uses.
    # Example: " Cambridge STR-23961" -> "CAMBRIDGE STR-23961" -> "STR-23961"
    #          "STR 211716"           -> "STR211716"           -> "STR-211716"
    lic = listings["license"].fillna("none").str.strip().str.upper()
    lic = lic.str.replace("CAMBRIDGE", "").str.replace(" ", "")
    lic = lic.str.replace("STR-", "STR").str.replace("STR", "STR-")
    listings["license"] = lic
    listings["permit"] = lic.str.startswith("STR-")
    return listings


def load_reviews():
    reviews = pd.read_csv(REVIEWS_PATH)
    reviews["date"] = pd.to_datetime(reviews["date"], errors="coerce")
    reviews = reviews.dropna(subset=["date"])
    reviews["year"] = reviews["date"].dt.year
    reviews["month"] = reviews["date"].dt.month   # 1 to 12
    # No drop_duplicates: the file has no review id, so two rows with the same listing and
    # date are two different guests, not a copy.
    return reviews


#[REUSE_FUNC]
# IDENTIFY & EXPLAIN: AI wrote this so every chart in the app is drawn the same way: a
# subheader for the title, then st.bar_chart or st.line_chart with my axis labels.
# color=None and horizontal=False are default parameters, so the line chart uses the
# defaults and the bar charts pass their own color and horizontal=True.
# It is used three times: the Home page bar chart, page 2's bar chart, and page 3's line chart.
# Note: with horizontal=True, Streamlit puts x_label on the side (the names) and y_label
# along the bottom (the numbers), so the bar charts pass "" for x_label.
# Example: show_chart(counts, "bar", "Listings", "", "Number of listings",
# color="#7f7f7f", horizontal=True) draws gray sideways bars under the heading "Listings".
def show_chart(data, kind, title, x_label, y_label, color=None, horizontal=False):
    st.subheader(title)
    if kind == "bar":
        st.bar_chart(data, x_label=x_label, y_label=y_label, color=color,
                     horizontal=horizontal, sort=False)
    else:
        st.line_chart(data, x_label=x_label, y_label=y_label, color=color)


#[INPUT_CHECK]
# AUGMENT: AI used a price slider. I changed it to a text box, because a parent types their
# budget, and added the checks: try/except for text that is not a number, and if statements
# for an empty box and a budget of 0 or less. Each one tells the user what to type instead.
# Example: "$250" -> 250.0, "abc" -> None plus a warning, "-5" -> None plus a warning.
def read_budget(text):
    text = text.strip().replace("$", "").replace(",", "")
    if text == "":
        st.warning("Type a nightly budget in dollars, for example 300.")
        return None
    try:
        budget = float(text)
    except ValueError:
        st.warning(f"'{text}' is not a number. Type only digits, for example 300.")
        return None
    if budget <= 0:
        st.warning("Your budget has to be more than $0.")
        return None
    return budget


def page_home(listings, reviews):
    st.title("Graduation Weekend in Cambridge")
    st.write("This app uses Airbnb data from September 2026 to help a parent find a "
             "well reviewed place within budget, compare neighborhoods, and see which "
             "months are busiest.")
    left, middle, right = st.columns(3)
    with left:
        st.metric("Listings", len(listings))
    with middle:
        st.metric("Neighborhoods", listings["neighbourhood"].nunique())
    with right:
        st.metric("Reviews", len(reviews))

    counts = listings["neighbourhood"].value_counts()
    show_chart(counts, "bar", "Listings in Each Neighborhood", "", "Number of listings",
               color="#7f7f7f", horizontal=True)

    st.header("Things to keep in mind")
    st.write(f"- {listings['price'].isna().sum()} listings have no price, so they are left "
             "out of anything that uses price.")
    st.write("- Prices are from September. Hosts often charge more on graduation weekend.")
    st.write("- A few listings cost over $1,000 a night, so page 2 uses the median price, "
             "which those few do not pull up the way they pull up the average.")
    st.write("- Guests review after they stay, so reviews show when people stayed.")


def page_find(listings):
    st.title("1. Find a Place")
    with st.sidebar:
        room = st.radio("Room type", list(ROOM_TYPES.keys()))
        budget_text = st.text_input("Most you will pay per night ($)", "300")
        min_reviews = st.slider("At least this many reviews", 0, 100, 10)
        permit_only = st.checkbox("Only listings with a city permit")
    st.write(ROOM_TYPES[room]["note"])

    budget = read_budget(budget_text)
    if budget is None:
        return

    # Three conditions joined with &. A missing price fails the test, so it drops out.
    shown = listings[(listings["room_type"] == room)
                     & (listings["price"] <= budget)
                     & (listings["number_of_reviews"] >= min_reviews)]
    if permit_only:
        shown = shown[shown["permit"]]
    if len(shown) == 0:
        st.warning("No listings match. Try a higher budget or fewer reviews.")
        return
    shown = shown.sort_values("number_of_reviews", ascending=False)

    #[MANUAL_CALC]
    # IDENTIFY & EXPLAIN: AI wrote this loop to average the matching prices without pandas.
    # It adds each price to a total and counts them, then divides.
    # Example: 100, 200, 300 -> total 600, count 3, average 200.0.
    total = 0
    count = 0
    for price in shown["price"]:
        total = total + price
        count = count + 1
    loop_average = total / count

    # Compare my loop with pandas .mean(); round both to cents so tiny float differences
    # do not count as a mismatch.
    pandas_average = shown["price"].mean()
    if round(loop_average, 2) == round(pandas_average, 2):
        check = "matches"
    else:
        check = "does NOT match"

    left, right = st.columns(2)
    with left:
        st.metric("Matching listings", len(shown))
    with right:
        st.metric("Average price per night", f"${loop_average:.2f}")


    # PyDeck map (not covered in class; built from the PyDeck docs).
    layer = pdk.Layer("ScatterplotLayer", data=shown,
                      get_position="[longitude, latitude]",
                      get_fill_color=ROOM_TYPES[room]["map_color"],
                      get_radius=60, pickable=True)
    view = pdk.ViewState(latitude=shown["latitude"].mean(),
                         longitude=shown["longitude"].mean(), zoom=12)
    tooltip = {"text": "{name}\n${price} per night\n{number_of_reviews} reviews"}
    st.pydeck_chart(pdk.Deck(layers=[layer], initial_view_state=view, tooltip=tooltip,
                             map_style="light"))

    st.header("Most-reviewed matches")
    st.dataframe(shown[["name", "neighbourhood", "price", "number_of_reviews",
                        "license"]].head(15))


def page_compare(listings):
    st.title("2. Compare Neighborhoods")
    counts = listings["neighbourhood"].value_counts()

    #[LIST_COMP]
    # IDENTIFY & EXPLAIN: AI wrote this to label each neighborhood with how many listings
    # it has, for the multiselect. It loops through each (name, count) pair in counts and
    # makes the string "Name (count)".
    # Example: {"East Cambridge": 291, "Agassiz": 83}
    #          -> ["East Cambridge (291)", "Agassiz (83)"]
    options = [f"{name} ({count})" for name, count in counts.items()]

    with st.sidebar:
        picked = st.multiselect("Neighborhoods", options, default=options[:5])
        room = st.radio("Room type", list(ROOM_TYPES.keys()))
    if len(picked) == 0:
        st.warning("Pick at least one neighborhood in the sidebar.")
        return

    # "East Cambridge (291)" -> "East Cambridge"
    chosen = [label.split(" (")[0] for label in picked]
    shown = listings[(listings["room_type"] == room)
                     & (listings["neighbourhood"].isin(chosen))].dropna(subset=["price"])
    if len(shown) == 0:
        st.warning("No priced listings of that room type there. Pick more neighborhoods.")
        return

    # Pivot table: one row per neighborhood with its median price, cheapest first.
    medians = shown.pivot_table(index="neighbourhood", values="price", aggfunc="median")
    medians = medians.sort_values("price")

    show_chart(medians, "bar", f"Median Nightly Price: {room}",
               "", "Median price (dollars per night)",
               color=ROOM_TYPES[room]["chart_color"], horizontal=True)

    # Fix from Test 3: with one neighborhood, it was called both cheapest and priciest.
    if len(medians) == 1:
        st.write(f"Only {medians['price'].idxmin()} has priced listings of this type. "
                 "Pick more neighborhoods to compare.")
    else:
        st.write(f"Cheapest: **{medians['price'].idxmin()}**. "
                 f"Most expensive: **{medians['price'].idxmax()}**.")


#[AI_REWRITE]
# REVISE / REWRITE. AI's version is below, commented out. It used merge, groupby, unstack,
# and the calendar module, none of which we covered, and a month with no reviews
# disappeared from its table (Cambridge Highlands, 2023-2025, came back with 10 months).
#
# def reviews_by_month(reviews, listings, neighbourhood, years):
#     merged = reviews.merge(listings[["id", "neighbourhood"]],
#                            left_on="listing_id", right_on="id")
#     merged = merged[merged["neighbourhood"] == neighbourhood]
#     merged = merged[merged["date"].dt.year.between(years[0], years[1])]
#     monthly = (merged.groupby([merged["date"].dt.year.rename("year"),
#                                merged["date"].dt.month.rename("month")])
#                .size().unstack(level=0).fillna(0).astype(int))
#     monthly.index = [calendar.month_abbr[m] for m in monthly.index]
#     return monthly
#
# My version uses only class tools, has a comment on each step, and always returns all
# 12 months.
def reviews_by_month(reviews, listings, neighbourhood, first_year, last_year):
    # Step 1: the ids of the listings in the chosen neighborhood.
    ids = listings[listings["neighbourhood"] == neighbourhood]["id"]
    # Step 2: reviews of those listings in the chosen years (isin and &).
    mine = reviews[(reviews["listing_id"].isin(ids))
                   & (reviews["year"] >= first_year)
                   & (reviews["year"] <= last_year)]
    # Step 3: a row per month, a column per year, counting reviews; 0 where there are none.
    table = mine.pivot_table(index="month", columns="year", values="listing_id",
                             aggfunc="count", fill_value=0)
    # Step 4: make sure all 12 months (1 to 12) are rows, adding 0 for a missing month
    # (reindex with fill_value, like the Earthquakes bar chart).
    table = table.reindex(range(1, 13), fill_value=0)
    return table


def page_when(listings, reviews):
    st.title("3. When to Book")
    with st.sidebar:
        neighbourhood = st.selectbox("Neighborhood",
                                     sorted(listings["neighbourhood"].unique()))
        first_year = st.slider("From year", 2021, 2026, 2023)
        last_year = st.slider("To year", 2021, 2026, 2025)
    if first_year > last_year:
        st.warning("'From year' has to be the same as or before 'To year'.")
        return

    table = reviews_by_month(reviews, listings, neighbourhood, first_year, last_year)

    # Find the busiest month with a loop and two variables, adding up each month's row.
    busiest = 0
    most = 0
    for month in table.index:
        count = table.loc[month].sum()
        if count > most:
            most = count
            busiest = month
    if most == 0:
        st.warning("No reviews for those years. Try a wider range.")
        return

    show_chart(table, "line", f"Reviews per Month: {neighbourhood}",
               "Month (1 = Jan, 12 = Dec)", "Number of reviews")

    st.write(f"Busiest month: **{MONTHS[busiest - 1]}** ({most} reviews). Graduation is "
             "in May (month 5), so book early if May is near the top.")
    st.write("2026 data stops in September, so its fall months look low.")


try:
    listings = load_listings()
    reviews = load_reviews()
    loaded = True
except FileNotFoundError:
    st.error("Data files not found. Keep the data folder next to app.py.")
    loaded = False

if loaded:
    with st.sidebar:
        page = st.radio("Go to", ["Home", "1. Find a Place", "2. Compare Neighborhoods",
                                  "3. When to Book"])
    if page == "Home":
        page_home(listings, reviews)
    elif page == "1. Find a Place":
        page_find(listings)
    elif page == "2. Compare Neighborhoods":
        page_compare(listings)
    else:
        page_when(listings, reviews)
