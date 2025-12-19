import streamlit as st
import pandas as pd
import sqlite3
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go
from io import BytesIO

# إعداد الصفحة وتغيير الاتجاه للعربية
st.set_page_config(
    page_title="نظام إدارة مبيعات البجامات",
    layout="wide",
    initial_sidebar_state="expanded",
    page_icon="👕"
)

# Custom CSS for RTL and better styling
st.markdown("""
<style>
    .main {
        direction: rtl;
        text-align: right;
    }
    .stMetric {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 10px;
        color: white;
    }
    .stMetric label {
        color: white !important;
    }
    .stMetric .metric-value {
        color: white !important;
    }
    h1, h2, h3 {
        color: #667eea;
    }
    .stButton>button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 10px 24px;
        font-weight: bold;
    }
    .stButton>button:hover {
        background: linear-gradient(135deg, #764ba2 0%, #667eea 100%);
    }
    div[data-testid="stExpander"] {
        background-color: #f8f9fa;
        border-radius: 10px;
        border: 2px solid #667eea;
    }
</style>
""", unsafe_allow_html=True)

# دالة للربط بقاعدة البيانات
@st.cache_resource
def init_db():
    conn = sqlite3.connect('pajama_store.db', check_same_thread=False)
    c = conn.cursor()
    
    # جدول المنتجات
    c.execute('''CREATE TABLE IF NOT EXISTS products 
                 (sku TEXT PRIMARY KEY, 
                  name TEXT NOT NULL, 
                  category TEXT, 
                  size TEXT, 
                  color TEXT, 
                  cost_price REAL NOT NULL, 
                  selling_price REAL NOT NULL, 
                  stock INTEGER DEFAULT 0,
                  created_at TEXT DEFAULT CURRENT_TIMESTAMP)''')
    
    # جدول الطلبات
    c.execute('''CREATE TABLE IF NOT EXISTS orders 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  order_number TEXT UNIQUE,
                  customer_name TEXT NOT NULL, 
                  phone TEXT, 
                  city TEXT, 
                  shipping_company TEXT, 
                  status TEXT DEFAULT 'قيد الانتظار', 
                  items_count INTEGER,
                  total_price REAL, 
                  shipping_cost REAL DEFAULT 0, 
                  date TEXT,
                  sku TEXT,
                  return_reason TEXT,
                  created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY (sku) REFERENCES products(sku))''')
    
    conn.commit()
    return conn

conn = init_db()

# دوال مساعدة
def get_products_df():
    return pd.read_sql("SELECT * FROM products ORDER BY created_at DESC", conn)

def get_orders_df():
    return pd.read_sql("SELECT * FROM orders ORDER BY date DESC, created_at DESC", conn)

def generate_order_number():
    """توليد رقم طلب فريد"""
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    return f"ORD-{timestamp}"

def calculate_profit(df_orders, df_products):
    """حساب الأرباح"""
    total_revenue = 0
    total_cost = 0
    
    delivered_orders = df_orders[df_orders['status'] == 'تم التسليم']
    
    for _, order in delivered_orders.iterrows():
        total_revenue += order['total_price']
        
        product = df_products[df_products['sku'] == order['sku']]
        if not product.empty:
            cost = product.iloc[0]['cost_price'] * order['items_count']
            total_cost += cost
    
    return total_revenue, total_cost, total_revenue - total_cost

def export_to_excel(df, filename):
    """تصدير البيانات إلى Excel"""
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='البيانات')
    return output.getvalue()

# --- القائمة الجانبية (Navigation) ---
st.sidebar.title("👕 نظام إدارة البجامات")
st.sidebar.markdown("---")

menu = ["📊 لوحة التحكم", "📦 إدارة المخزون", "➕ إضافة طلب جديد", 
        "🚚 تتبع الشحنات", "📈 التقارير والأرباح"]
choice = st.sidebar.radio("القائمة الرئيسية", menu, label_visibility="collapsed")

st.sidebar.markdown("---")
st.sidebar.info("💡 **نصيحة اليوم**\nتابع مخزونك بشكل يومي لتجنب نفاذ المنتجات المطلوبة")

# --- 1. لوحة التحكم (Dashboard) ---
if choice == "📊 لوحة التحكم":
    st.title("📊 لوحة التحكم - ملخص الأداء")
    
    df_prods = get_products_df()
    df_orders = get_orders_df()
    
    # الإحصائيات الرئيسية
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        total_orders = len(df_orders)
        st.metric("📦 إجمالي الطلبات", total_orders)
    
    with col2:
        if not df_orders.empty:
            delivered = len(df_orders[df_orders['status'] == 'تم التسليم'])
            st.metric("✅ طلبات مسلمة", delivered)
        else:
            st.metric("✅ طلبات مسلمة", 0)
    
    with col3:
        if not df_orders.empty:
            total_sales = df_orders[df_orders['status'] == 'تم التسليم']['total_price'].sum()
            st.metric("💰 إجمالي المبيعات", f"{total_sales:,.0f} ج.م")
        else:
            st.metric("💰 إجمالي المبيعات", "0 ج.م")
    
    with col4:
        if not df_prods.empty:
            low_stock = len(df_prods[df_prods['stock'] < 10])
            st.metric("⚠️ تحذير مخزون", low_stock, delta=None if low_stock == 0 else "انتبه!")
        else:
            st.metric("⚠️ تحذير مخزون", 0)
    
    st.markdown("---")
    
    # الرسوم البيانية
    if not df_orders.empty:
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📈 حركة المبيعات")
            df_orders_sorted = df_orders.sort_values('date')
            fig = px.line(df_orders_sorted, x='date', y='total_price', 
                         title='إجمالي المبيعات بمرور الوقت',
                         labels={'date': 'التاريخ', 'total_price': 'المبيعات (ج.م)'})
            fig.update_traces(line_color='#667eea', line_width=3)
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.subheader("📊 حالة الطلبات")
            status_counts = df_orders['status'].value_counts()
            fig = px.pie(values=status_counts.values, names=status_counts.index,
                        title='توزيع حالات الطلبات',
                        color_discrete_sequence=px.colors.qualitative.Set3)
            st.plotly_chart(fig, use_container_width=True)
    
    # آخر الطلبات
    st.subheader("📋 آخر الطلبات (أحدث 5)")
    if not df_orders.empty:
        recent_orders = df_orders.head(5)[['order_number', 'customer_name', 'city', 
                                           'items_count', 'total_price', 'status', 'date']]
        recent_orders.columns = ['رقم الطلب', 'اسم العميل', 'المحافظة', 
                                 'عدد القطع', 'الإجمالي', 'الحالة', 'التاريخ']
        st.dataframe(recent_orders, use_container_width=True, hide_index=True)
    else:
        st.info("لا توجد طلبات بعد. ابدأ بإضافة طلب جديد!")
    
    # تنبيهات المخزون
    if not df_prods.empty:
        low_stock_products = df_prods[df_prods['stock'] < 10]
        if not low_stock_products.empty:
            st.warning(f"⚠️ **تحذير:** هناك {len(low_stock_products)} منتج على وشك النفاذ!")
            with st.expander("عرض المنتجات"):
                st.dataframe(low_stock_products[['sku', 'name', 'stock']], 
                           use_container_width=True, hide_index=True)

# --- 2. إدارة المخزون ---
elif choice == "📦 إدارة المخزون":
    st.title("📦 إدارة المنتجات والمخزون")
    
    tab1, tab2 = st.tabs(["➕ إضافة منتج جديد", "📋 المخزون الحالي"])
    
    with tab1:
        st.subheader("إضافة موديل جديد")
        
        with st.form("product_form", clear_on_submit=True):
            col1, col2 = st.columns(2)
            
            with col1:
                sku = st.text_input("الكود (SKU) *", placeholder="مثال: PJ-001")
                name = st.text_input("اسم الموديل *", placeholder="مثال: بجامة شتوي فاخرة")
                category = st.selectbox("النوع *", 
                    ["حريمي شتوي", "حريمي صيفي", "رجالي شتوي", "رجالي صيفي", "أطفال شتوي", "أطفال صيفي"])
                size = st.selectbox("المقاس *", ["S", "M", "L", "XL", "XXL", "XXXL"])
            
            with col2:
                color = st.text_input("اللون *", placeholder="مثال: أزرق داكن")
                cost_price = st.number_input("سعر التكلفة (ج.م) *", min_value=0.0, step=10.0)
                selling_price = st.number_input("سعر البيع (ج.م) *", min_value=0.0, step=10.0)
                stock = st.number_input("الكمية المتاحة *", min_value=0, step=1, value=0)
            
            col1, col2, col3 = st.columns([1, 1, 2])
            with col1:
                submitted = st.form_submit_button("💾 حفظ المنتج", use_container_width=True)
            
            if submitted:
                if not sku or not name:
                    st.error("⚠️ الرجاء ملء جميع الحقول المطلوبة (*)!")
                elif selling_price < cost_price:
                    st.warning("⚠️ تحذير: سعر البيع أقل من سعر التكلفة!")
                else:
                    try:
                        conn.execute("""INSERT INTO products 
                                     (sku, name, category, size, color, cost_price, selling_price, stock) 
                                     VALUES (?,?,?,?,?,?,?,?)""", 
                                     (sku, name, category, size, color, cost_price, selling_price, stock))
                        conn.commit()
                        st.success(f"✅ تمت إضافة المنتج '{name}' بنجاح!")
                        st.rerun()
                    except sqlite3.IntegrityError:
                        st.error(f"❌ الكود {sku} موجود بالفعل! استخدم كود مختلف.")
    
    with tab2:
        st.subheader("المخزون الحالي")
        
        df_prods = get_products_df()
        
        if df_prods.empty:
            st.info("📦 المخزون فارغ. ابدأ بإضافة منتجات جديدة!")
        else:
            # فلاتر البحث
            col1, col2, col3 = st.columns(3)
            with col1:
                search = st.text_input("🔍 البحث", placeholder="ابحث بالاسم أو الكود...")
            with col2:
                filter_category = st.selectbox("تصفية حسب النوع", 
                    ["الكل"] + df_prods['category'].unique().tolist())
            with col3:
                filter_size = st.selectbox("تصفية حسب المقاس", 
                    ["الكل"] + df_prods['size'].unique().tolist())
            
            # تطبيق الفلاتر
            filtered_df = df_prods.copy()
            if search:
                filtered_df = filtered_df[
                    filtered_df['name'].str.contains(search, case=False, na=False) |
                    filtered_df['sku'].str.contains(search, case=False, na=False)
                ]
            if filter_category != "الكل":
                filtered_df = filtered_df[filtered_df['category'] == filter_category]
            if filter_size != "الكل":
                filtered_df = filtered_df[filtered_df['size'] == filter_size]
            
            # عرض البيانات
            st.dataframe(
                filtered_df[['sku', 'name', 'category', 'size', 'color', 
                            'cost_price', 'selling_price', 'stock']],
                use_container_width=True,
                hide_index=True,
                column_config={
                    "sku": "الكود",
                    "name": "اسم المنتج",
                    "category": "النوع",
                    "size": "المقاس",
                    "color": "اللون",
                    "cost_price": st.column_config.NumberColumn("سعر التكلفة", format="%.2f ج.م"),
                    "selling_price": st.column_config.NumberColumn("سعر البيع", format="%.2f ج.م"),
                    "stock": st.column_config.NumberColumn("الكمية المتاحة"),
                }
            )
            
            # إحصائيات المخزون
            st.markdown("---")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("إجمالي المنتجات", len(filtered_df))
            with col2:
                st.metric("إجمالي القطع", filtered_df['stock'].sum())
            with col3:
                total_value = (filtered_df['cost_price'] * filtered_df['stock']).sum()
                st.metric("قيمة المخزون", f"{total_value:,.0f} ج.م")
            
            # تصدير
            st.download_button(
                label="📥 تحميل المخزون (Excel)",
                data=export_to_excel(filtered_df, "inventory.xlsx"),
                file_name=f"inventory_{datetime.now().strftime('%Y%m%d')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

# --- 3. إضافة طلب جديد ---
elif choice == "➕ إضافة طلب جديد":
    st.title("➕ إنشاء أوردر جديد")
    
    df_prods = get_products_df()
    
    if df_prods.empty:
        st.warning("⚠️ يجب إضافة منتجات في المخزون أولاً!")
    else:
        with st.form("order_form", clear_on_submit=True):
            # معلومات العميل
            st.subheader("👤 معلومات العميل")
            col1, col2 = st.columns(2)
            with col1:
                cust_name = st.text_input("اسم العميل *", placeholder="الاسم الكامل")
                phone = st.text_input("رقم الموبايل *", placeholder="01xxxxxxxxx")
            with col2:
                cities = ["القاهرة", "الجيزة", "الإسكندرية", "الدقهلية", "الشرقية", 
                         "البحيرة", "المنوفية", "القليوبية", "كفر الشيخ", "أخرى"]
                city = st.selectbox("المحافظة *", cities)
                ship_comp = st.text_input("شركة الشحن *", placeholder="مثال: أرامكس")
            
            st.markdown("---")
            
            # معلومات المنتج
            st.subheader("📦 تفاصيل الطلب")
            
            # إنشاء قائمة بالمنتجات المتاحة فقط
            available_prods = df_prods[df_prods['stock'] > 0]
            
            if available_prods.empty:
                st.error("❌ لا توجد منتجات متاحة في المخزون!")
                st.stop()
            
            col1, col2 = st.columns(2)
            with col1:
                product_options = available_prods.apply(
                    lambda x: f"{x['sku']} - {x['name']} ({x['size']}, {x['color']}) - متاح: {x['stock']}", 
                    axis=1
                ).tolist()
                selected_product = st.selectbox("اختر المنتج *", product_options)
                sku_only = selected_product.split(" - ")[0]
            
            with col2:
                max_qty = available_prods[available_prods['sku'] == sku_only]['stock'].values[0]
                qty = st.number_input("عدد القطع *", min_value=1, max_value=max_qty, value=1)
            
            # حساب السعر
            price_per_item = available_prods[available_prods['sku'] == sku_only]['selling_price'].values[0]
            total_price = price_per_item * qty
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("سعر القطعة", f"{price_per_item:.2f} ج.م")
            with col2:
                ship_cost = st.number_input("تكلفة الشحن (ج.م)", value=50.0, step=10.0)
            with col3:
                st.metric("الإجمالي النهائي", f"{total_price + ship_cost:.2f} ج.م")
            
            col1, col2 = st.columns(2)
            with col1:
                order_date = st.date_input("تاريخ الطلب *", value=datetime.now())
            with col2:
                status = st.selectbox("حالة الطلب", 
                    ["قيد الانتظار", "تم الشحن", "تم التسليم", "مرتجع", "ملغي"])
            
            st.markdown("---")
            
            # زر الحفظ
            col1, col2, col3 = st.columns([1, 1, 2])
            with col1:
                submitted = st.form_submit_button("✅ تأكيد الطلب", use_container_width=True)
            
            if submitted:
                if not cust_name or not phone:
                    st.error("⚠️ الرجاء ملء جميع الحقول المطلوبة!")
                else:
                    try:
                        order_number = generate_order_number()
                        
                        conn.execute("""INSERT INTO orders 
                                     (order_number, customer_name, phone, city, shipping_company, 
                                      status, items_count, total_price, shipping_cost, date, sku) 
                                     VALUES (?,?,?,?,?,?,?,?,?,?,?)""", 
                                     (order_number, cust_name, phone, city, ship_comp, status, 
                                      qty, total_price, ship_cost, order_date.strftime("%Y-%m-%d"), sku_only))
                        
                        # خصم من المخزون إذا لم يكن الطلب ملغي
                        if status != "ملغي":
                            conn.execute("UPDATE products SET stock = stock - ? WHERE sku = ?", 
                                       (qty, sku_only))
                        
                        conn.commit()
                        
                        st.success(f"""
                        ✅ **تم تسجيل الطلب بنجاح!**
                        
                        - رقم الطلب: **{order_number}**
                        - العميل: **{cust_name}**
                        - الإجمالي: **{total_price + ship_cost:.2f} ج.م**
                        """)
                        
                        st.balloons()
                        
                    except Exception as e:
                        st.error(f"❌ حدث خطأ: {str(e)}")

# --- 4. تتبع الشحنات والمرتجعات ---
elif choice == "🚚 تتبع الشحنات":
    st.title("🚚 تتبع حالات الشحن والمرتجعات")
    
    df_orders = get_orders_df()
    
    if df_orders.empty:
        st.info("📦 لا توجد طلبات بعد.")
    else:
        # فلاتر
        col1, col2, col3 = st.columns(3)
        with col1:
            status_filter = st.selectbox("حالة الطلب", 
                ["الكل", "قيد الانتظار", "تم الشحن", "تم التسليم", "مرتجع", "ملغي"])
        with col2:
            date_from = st.date_input("من تاريخ", value=datetime.now() - timedelta(days=30))
        with col3:
            date_to = st.date_input("إلى تاريخ", value=datetime.now())
        
        # تطبيق الفلاتر
        filtered_orders = df_orders.copy()
        if status_filter != "الكل":
            filtered_orders = filtered_orders[filtered_orders['status'] == status_filter]
        
        filtered_orders = filtered_orders[
            (pd.to_datetime(filtered_orders['date']) >= pd.to_datetime(date_from)) &
            (pd.to_datetime(filtered_orders['date']) <= pd.to_datetime(date_to))
        ]
        
        st.markdown(f"**عدد الطلبات: {len(filtered_orders)}**")
        
        # عرض الطلبات
        for index, row in filtered_orders.iterrows():
            with st.expander(f"🔖 طلب #{row['order_number']} - {row['customer_name']} - {row['status']}"):
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write(f"**📞 الموبايل:** {row['phone']}")
                    st.write(f"**📍 المحافظة:** {row['city']}")
                    st.write(f"**🚚 شركة الشحن:** {row['shipping_company']}")
                    st.write(f"**📦 عدد القطع:** {row['items_count']}")
                
                with col2:
                    st.write(f"**💰 الإجمالي:** {row['total_price']:.2f} ج.م")
                    st.write(f"**🚛 تكلفة الشحن:** {row['shipping_cost']:.2f} ج.م")
                    st.write(f"**📅 التاريخ:** {row['date']}")
                    st.write(f"**🏷️ المنتج:** {row['sku']}")
                
                # تحديث الحالة
                col1, col2, col3 = st.columns([2, 2, 1])
                with col1:
                    new_status = st.selectbox(
                        "تغيير الحالة",
                        ["قيد الانتظار", "تم الشحن", "تم التسليم", "مرتجع", "ملغي"],
                        index=["قيد الانتظار", "تم الشحن", "تم التسليم", "مرتجع", "ملغي"].index(row['status']),
                        key=f"status_{row['id']}"
                    )
                
                with col2:
                    return_reason = st.text_input(
                        "سبب المرتجع (إن وجد)",
                        value=row['return_reason'] if row['return_reason'] else "",
                        key=f"reason_{row['id']}"
                    )
                
                with col3:
                    if st.button("💾 تحديث", key=f"btn_{row['id']}", use_container_width=True):
                        # إذا تغيرت الحالة من غير مرتجع إلى مرتجع
                        if row['status'] != "مرتجع" and new_status == "مرتجع":
                            conn.execute("UPDATE products SET stock = stock + ? WHERE sku = ?", 
                                       (row['items_count'], row['sku']))
                        # إذا تغيرت الحالة من مرتجع إلى أي شيء آخر
                        elif row['status'] == "مرتجع" and new_status != "مرتجع":
                            conn.execute("UPDATE products SET stock = stock - ? WHERE sku = ?", 
                                       (row['items_count'], row['sku']))
                        
                        conn.execute(
                            "UPDATE orders SET status = ?, return_reason = ? WHERE id = ?", 
                            (new_status, return_reason if new_status == "مرتجع" else None, row['id'])
                        )
                        conn.commit()
                        st.success("✅ تم التحديث بنجاح!")
                        st.rerun()

# --- 5. التقارير ---
elif choice == "📈 التقارير والأرباح":
    st.title("📈 تقارير الأرباح والخسائر")
    
    df_orders = get_orders_df()
    df_prods = get_products_df()
    
    if df_orders.empty:
        st.info("📊 لا توجد بيانات كافية لإنشاء التقارير.")
    else:
        # فلتر التاريخ
        col1, col2, col3 = st.columns(3)
        with col1:
            report_type = st.selectbox("نوع التقرير", ["يومي", "أسبوعي", "شهري", "مخصص"])
        
        if report_type == "يومي":
            date_from = date_to = datetime.now()
        elif report_type == "أسبوعي":
            date_to = datetime.now()
            date_from = date_to - timedelta(days=7)
        elif report_type == "شهري":
            date_to = datetime.now()
            date_from = date_to - timedelta(days=30)
        else:
            with col2:
                date_from = st.date_input("من تاريخ", value=datetime.now() - timedelta(days=30))
            with col3:
                date_to = st.date_input("إلى تاريخ", value=datetime.now())
        
        # تصفية البيانات
        filtered_orders = df_orders[
            (pd.to_datetime(df_orders['date']) >= pd.to_datetime(date_from)) &
            (pd.to_datetime(df_orders['date']) <= pd.to_datetime(date_to))
        ].copy()
        
        # حساب الأرباح
        total_revenue, total_cost, net_profit = calculate_profit(filtered_orders, df_prods)
        
        delivered_orders = filtered_orders[filtered_orders['status'] == 'تم التسليم']
        returned_orders = filtered_orders[filtered_orders['status'] == 'مرتجع']
        
        # عرض الإحصائيات
        st.markdown("### 💰 الملخص المالي")
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("إجمالي الإيرادات", f"{total_revenue:,.0f} ج.م")
        with col2:
            st.metric("تكلفة البضاعة", f"{total_cost:,.0f} ج.م")
        with col3:
            profit_color = "normal" if net_profit >= 0 else "inverse"
            st.metric("صافي الربح", f"{net_profit:,.0f} ج.م", 
                     delta=f"{(net_profit/total_revenue*100) if total_revenue > 0 else 0:.1f}%")
        with col4:
            st.metric("عدد المبيعات", len(delivered_orders))
        
        st.markdown("---")
        
        # إحصائيات إضافية
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### 📊 تفاصيل الطلبات")
            total_items = delivered_orders['items_count'].sum()
            avg_order = delivered_orders['total_price'].mean() if not delivered_orders.empty else 0
            
            st.write(f"- **إجمالي القطع المباعة:** {total_items}")
            st.write(f"- **متوسط قيمة الطلب:** {avg_order:.2f} ج.م")
            st.write(f"- **عدد المرتجعات:** {len(returned_orders)}")
            st.write(f"- **نسبة المرتجعات:** {(len(returned_orders)/len(filtered_orders)*100) if len(filtered_orders) > 0 else 0:.1f}%")
        
        with col2:
            st.markdown("### 🏆 أفضل المنتجات مبيعاً")
            if not delivered_orders.empty:
                top_products = delivered_orders.groupby('sku')['items_count'].sum().sort_values(ascending=False).head(5)
                for sku, count in top_products.items():
                    product_name = df_prods[df_prods['sku'] == sku]['name'].values[0] if not df_prods[df_prods['sku'] == sku].empty else sku
                    st.write(f"- **{product_name}:** {count} قطعة")
        
        st.markdown("---")
        
        # جدول التفاصيل
        st.markdown("### 📋 تفاصيل المبيعات حسب المنتج")
        
        if not delivered_orders.empty:
            product_report = []
            
            for sku in delivered_orders['sku'].unique():
                product_orders = delivered_orders[delivered_orders['sku'] == sku]
                product_info = df_prods[df_prods['sku'] == sku]
                
                if not product_info.empty:
                    product_name = product_info.iloc[0]['name']
                    cost_price = product_info.iloc[0]['cost_price']
                    
                    quantity_sold = product_orders['items_count'].sum()
                    revenue = product_orders['total_price'].sum()
                    cost = cost_price * quantity_sold
                    profit = revenue - cost
                    
                    product_report.append({
                        'الكود': sku,
                        'المنتج': product_name,
                        'الكمية المباعة': quantity_sold,
                        'إجمالي المبيعات': f"{revenue:.2f} ج.م",
                        'التكلفة': f"{cost:.2f} ج.م",
                        'الربح': f"{profit:.2f} ج.م",
                        'هامش الربح': f"{(profit/revenue*100) if revenue > 0 else 0:.1f}%"
                    })
            
            report_df = pd.DataFrame(product_report)
            st.dataframe(report_df, use_container_width=True, hide_index=True)
            
            # تصدير التقارير
            st.markdown("---")
            col1, col2 = st.columns(2)
            
            with col1:
                st.download_button(
                    label="📥 تحميل تقرير المنتجات (Excel)",
                    data=export_to_excel(report_df, "product_report.xlsx"),
                    file_name=f"product_report_{datetime.now().strftime('%Y%m%d')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
            
            with col2:
                st.download_button(
                    label="📥 تحميل تقرير الطلبات (Excel)",
                    data=export_to_excel(filtered_orders, "orders_report.xlsx"),
                    file_name=f"orders_report_{datetime.now().strftime('%Y%m%d')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )

# Footer
st.sidebar.markdown("---")
st.sidebar.markdown("### 📞 الدعم الفني")
st.sidebar.info("لأي استفسارات أو مشاكل تقنية، تواصل معنا")
st.sidebar.markdown("💻 **تم التطوير بواسطة Claude AI**")
