import streamlit as st
import pandas as pd
from datetime import datetime
import io

st.set_page_config(page_title="Retail Product Lookup (Local)", layout="wide")

st.title("Retail Sales — Product Lookup (Local DataFrame)")
st.markdown(
    """
This app uses a **local in-memory DataFrame** (no MongoDB).  
Type a product name (partial or full) and the app will search the in-memory products list and display matching rows.
You can also add new products (stored in session state) and export results as CSV.
"""
)

# ---------------------------
# Sample in-memory dataset
# ---------------------------
SAMPLE_PRODUCTS = [
    {
        "product_name": "Running Shoes",
        "sku": "SH-001",
        "category": "Shoes",
        "price": 2499,
        "stock": 120,
        "city": "Mumbai",
        "vendor": "SportCo",
        "last_updated": "2025-10-10T09:30:00"
    },
    {
        "product_name": "Leather Bag",
        "sku": "BG-045",
        "category": "Bags",
        "price": 3499,
        "stock": 45,
        "city": "Delhi",
        "vendor": "BagWorks",
        "last_updated": "2025-09-02T11:00:00"
    },
    {
        "product_name": "Analog Watch",
        "sku": "WT-210",
        "category": "Watches",
        "price": 1999,
        "stock": 80,
        "city": "Kolkata",
        "vendor": "TimeKeep",
        "last_updated": "2025-08-18T15:20:00"
    },
    {
        "product_name": "Sports T-Shirt",
        "sku": "TS-333",
        "category": "Apparel",
        "price": 799,
        "stock": 200,
        "city": "Mumbai",
        "vendor": "FitWear",
        "last_updated": "2025-10-01T08:00:00"
    }
]

# Initialize DataFrame in session_state so additions persist during the app session
if "products_df" not in st.session_state:
    st.session_state["products_df"] = pd.DataFrame(SAMPLE_PRODUCTS)

# Helper to get the DataFrame
def get_products_df():
    return st.session_state["products_df"]

# ---------------------------
# Sidebar filters
# ---------------------------
st.sidebar.header("Search / Filter Options")
min_price = st.sidebar.number_input("Minimum price", min_value=0, value=0, step=1)
max_price = st.sidebar.number_input("Maximum price (0 = no max)", min_value=0, value=0, step=1)
city_filter = st.sidebar.text_input("Filter by city (optional)", value="").strip()
category_filter = st.sidebar.text_input("Filter by category (optional)", value="").strip()

# ---------------------------
# Add new product form (optional)
# ---------------------------
with st.sidebar.expander("Add a new product (in-memory)", expanded=False):
    with st.form("add_product_form"):
        pn = st.text_input("Product name")
        sku = st.text_input("SKU")
        category = st.text_input("Category")
        price = st.number_input("Price", min_value=0, value=0, step=1)
        stock = st.number_input("Stock", min_value=0, value=0, step=1)
        city = st.text_input("City")
        vendor = st.text_input("Vendor")
        submitted_add = st.form_submit_button("Add product")
    if submitted_add:
        # minimal validation
        if not pn or not sku:
            st.sidebar.warning("Please provide at least Product name and SKU.")
        else:
            new_row = {
                "product_name": pn.strip(),
                "sku": sku.strip(),
                "category": category.strip() if category else "",
                "price": int(price),
                "stock": int(stock),
                "city": city.strip().title() if city else "",
                "vendor": vendor.strip(),
                "last_updated": datetime.utcnow().isoformat()
            }
            df = get_products_df()
            df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
            st.session_state["products_df"] = df  # save back to session state
            st.sidebar.success(f"Added product: {pn}")

# ---------------------------
# Main search form
# ---------------------------
with st.form("search_form"):
    product_query = st.text_input("Product name (partial or full)", placeholder="e.g. shoes, bag, watch")
    search_btn = st.form_submit_button("Search")

if search_btn:
    df = get_products_df().copy()

    # Apply product name filter (case-insensitive, contains)
    if product_query:
        df = df[df["product_name"].str.contains(product_query, case=False, na=False)]

    # Apply price filters
    if min_price > 0:
        df = df[df["price"] >= min_price]
    if max_price > 0:
        df = df[df["price"] <= max_price]

    # City filter
    if city_filter:
        df = df[df["city"].str.contains(city_filter, case=False, na=False)]

    # Category filter
    if category_filter:
        df = df[df["category"].str.contains(category_filter, case=False, na=False)]

    if df.empty:
        st.info("No products found matching your query.")
    else:
        st.success(f"Found {len(df)} product(s).")
        # Reorder columns for nicer display if they exist
        preferred_cols = ["product_name", "sku", "category", "price", "stock", "city", "vendor", "last_updated"]
        cols = [c for c in preferred_cols if c in df.columns] + [c for c in df.columns if c not in preferred_cols]
        df = df[cols]

        st.dataframe(df, use_container_width=True)

        # Show JSON of selected product
        st.markdown("---")
        st.subheader("Product details (JSON)")
        idx = st.selectbox(
            "Select a product to view full record",
            options=list(df.index),
            format_func=lambda i: df.loc[i, "product_name"]
        )
        st.json(df.loc[idx].to_dict())

        # Export filtered results to CSV
        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download results as CSV",
            data=csv,
            file_name="products_search_results.csv",
            mime="text/csv"
        )

# ---------------------------
# Quick stats (always visible)
# ---------------------------
st.sidebar.markdown("---")
st.sidebar.subheader("Quick Stats (All products)")
df_all = get_products_df()
st.sidebar.write(f"Total products: {len(df_all)}")
if not df_all.empty:
    st.sidebar.write("Price range:",
                     int(df_all["price"].min()), "–", int(df_all["price"].max()))
    st.sidebar.write("Cities:", ", ".join(sorted(df_all["city"].dropna().unique())))

st.markdown("---")
st.caption("This app stores data in-memory for the duration of the Streamlit session. Refreshing the page will reset the in-memory dataset back to the initial sample unless you add new rows during this session.")