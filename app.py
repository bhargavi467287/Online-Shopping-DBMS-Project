import streamlit as st
import pyodbc
import pandas as pd
from datetime import date

# ================= DATABASE CONNECTION =================
conn = pyodbc.connect(
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=localhost;"   # change if needed
    "DATABASE=OnlineShoppingDB;"
    "Trusted_Connection=yes;"
)

cursor = conn.cursor()

# ================= UI STYLE =================
st.markdown("""
<style>

/* LIGHT BACKGROUND */
[data-testid="stAppViewContainer"] {
    background: linear-gradient(135deg, #f5f7fa, #e4ecf7);
}

/* HIGHLIGHTED WATERMARK */
[data-testid="stAppViewContainer"]::before {
    content: "GenZ Shoppings";
    position: fixed;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%) rotate(-12deg);
    font-size: 130px;
    color: rgba(0, 0, 0, 0.08);   /* slightly visible */
    text-shadow: 2px 2px 8px rgba(0,0,0,0.05); /* soft glow */
    letter-spacing: 5px;
    white-space: nowrap;
    z-index: 0;
}

/* Keep content above */
.block-container {
    position: relative;
    z-index: 1;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: #f0f2f6;
}

/* Product Card */
.product-card {
    background-color: white;
    padding: 12px;
    border-radius: 12px;
    text-align: center;
    margin-bottom: 15px;
    box-shadow: 0px 2px 8px rgba(0,0,0,0.1);
}

</style>
""", unsafe_allow_html=True)

st.title("🛒GenZ Shoppings")

# 🔍 SEARCH BAR
search_query = st.text_input("🔍 Search Product", "")

role = st.sidebar.selectbox("Login As", ["User", "Developer"])

# ================= USER =================
if role == "User":

    menu = ["Register", "View Products", "Place Order", "View Orders", "Return Product", "Rate Product"]
    choice = st.sidebar.selectbox("Menu", menu)

    # -------- REGISTER --------
    if choice == "Register":
        st.header("User Registration")

        name = st.text_input("Name")
        email = st.text_input("Email")
        password = st.text_input("Password")

        if st.button("Register"):
            cursor.execute(
                "INSERT INTO Users(name,email,password) VALUES(?,?,?)",
                (name, email, password)
            )
            conn.commit()
            st.success("User Registered")

    # -------- VIEW PRODUCTS --------
    elif choice == "View Products":

        st.header("🛍 Products")

        # 🔍 SEARCH
        if search_query:

            st.subheader("🔎 Search Results")

            products = pd.read_sql(f"""
                SELECT * FROM Products
                WHERE product_name LIKE '%{search_query}%'
            """, conn)

            if len(products) == 0:
                st.warning("No products found")

            cols = st.columns(3)

            for i, row in products.iterrows():
                with cols[i % 3]:

                    st.markdown('<div class="product-card">', unsafe_allow_html=True)

                    if row["image_url"]:
                        st.image(row["image_url"], width=150)

                    st.markdown(f"**{row['product_name']}**")
                    st.write(f"💰 ₹{row['final_price']}")

                    st.markdown('</div>', unsafe_allow_html=True)

        else:
            categories = pd.read_sql("SELECT * FROM Categories", conn)

            for _, cat in categories.iterrows():

                st.subheader(f"📂 {cat['category_name']}")

                products = pd.read_sql(f"""
                    SELECT * FROM Products
                    WHERE category_id = {cat['category_id']}
                """, conn)

                if len(products) == 0:
                    continue

                cols = st.columns(3)

                for i, row in products.iterrows():
                    with cols[i % 3]:

                        st.markdown('<div class="product-card">', unsafe_allow_html=True)

                        if row["image_url"]:
                            st.image(row["image_url"], width=150)

                        st.markdown(f"**{row['product_name']}**")
                        st.write(f"💰 ₹{row['final_price']}")
                        st.write(f"📦 Stock: {row['stock']}")

                        st.markdown('</div>', unsafe_allow_html=True)

    # -------- PLACE ORDER --------
    elif choice == "Place Order":

        st.header("Place Order")

        users = pd.read_sql("SELECT user_id,name FROM Users", conn)
        products = pd.read_sql("SELECT product_id,product_name,final_price FROM Products", conn)

        user = st.selectbox(
            "Select User",
            users["user_id"],
            format_func=lambda x: users[users["user_id"] == x]["name"].values[0]
        )

        product = st.selectbox(
            "Select Product",
            products["product_id"],
            format_func=lambda x: products[products["product_id"] == x]["product_name"].values[0]
        )

        qty = st.number_input("Quantity", min_value=1)

        if st.button("Place Order"):
            price = products[products["product_id"] == product]["final_price"].values[0]
            total = price * qty

            cursor.execute(
                "INSERT INTO Orders(user_id,order_date,total_amount) VALUES(?,?,?)",
                (user, date.today(), total)
            )
            conn.commit()

            cursor.execute("SELECT MAX(order_id) FROM Orders")
            order_id = cursor.fetchone()[0]

            cursor.execute(
                "INSERT INTO Order_Items(order_id,product_id,quantity,price) VALUES(?,?,?,?)",
                (order_id, product, qty, price)
            )
            conn.commit()

            st.success("Order Placed Successfully")

    # -------- VIEW ORDERS --------
    elif choice == "View Orders":

        st.header("Orders")

        query = """
        SELECT o.order_id,u.name,p.product_name,oi.quantity,oi.price,o.order_date
        FROM Orders o
        JOIN Users u ON o.user_id = u.user_id
        JOIN Order_Items oi ON o.order_id = oi.order_id
        JOIN Products p ON oi.product_id = p.product_id
        """

        df = pd.read_sql(query, conn)
        st.dataframe(df)

    # -------- RETURN --------
    elif choice == "Return Product":

        st.header("Return Product")

        order = st.number_input("Order ID")
        product = st.number_input("Product ID")
        reason = st.text_area("Reason")

        if st.button("Submit Return"):
            cursor.execute(
                "INSERT INTO Returns(order_id,product_id,reason) VALUES(?,?,?)",
                (order, product, reason)
            )
            conn.commit()
            st.success("Return Submitted")

    # -------- RATING --------
    elif choice == "Rate Product":

        st.header("Rate Product")

        product = st.number_input("Product ID")
        user = st.number_input("User ID")
        rating = st.slider("Rating", 1, 5)
        review = st.text_area("Review")

        if st.button("Submit Rating"):
            cursor.execute(
                "INSERT INTO Ratings(product_id,user_id,rating,review) VALUES(?,?,?,?)",
                (product, user, rating, review)
            )
            conn.commit()
            st.success("Rating Submitted")

# ================= DEVELOPER =================
else:

    menu = ["Add Category", "Add Product"]
    choice = st.sidebar.selectbox("Menu", menu)

    if choice == "Add Category":

        st.header("Add Category")

        cat = st.text_input("Category Name")

        if st.button("Add Category"):
            cursor.execute(
                "INSERT INTO Categories(category_name) VALUES(?)",
                (cat,)
            )
            conn.commit()
            st.success("Category Added")

    elif choice == "Add Product":

        st.header("Add Product")

        name = st.text_input("Product Name")
        price = st.number_input("Price")
        discount = st.number_input("Discount %")
        stock = st.number_input("Stock")
        image = st.text_input("Image URL")

        cats = pd.read_sql("SELECT * FROM Categories", conn)

        category = st.selectbox(
            "Select Category",
            cats["category_id"],
            format_func=lambda x: cats[cats["category_id"] == x]["category_name"].values[0]
        )

        if st.button("Add Product"):

            final_price = price - (price * discount / 100)

            cursor.execute("""
                INSERT INTO Products
                (product_name,price,discount,final_price,stock,image_url,category_id)
                VALUES(?,?,?,?,?,?,?)
            """, (name, price, discount, final_price, stock, image, category))

            conn.commit()
            st.success("Product Added Successfully")