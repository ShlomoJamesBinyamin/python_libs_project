import calendar
from itertools import groupby

import pandas as pd
import matplotlib.pyplot as plt
from IPython.core.display_functions import display
from fontTools.misc.filenames import userNameToFileName

month_labels = [calendar.month_abbr[m] for m in range(1, 13)]

def load_files():
    """checking func - UnImportant"""
    items = pd.read_csv("items.csv")
    customers = pd.read_csv("customers.csv")
    orders = pd.read_csv("orders.csv")
    order_items = pd.read_csv("order_items.csv")
    print(f"Files Fetched:\n    items:{items.shape}\n    customers:{customers.shape}\n    orders:{orders.shape}\n    order_items:{order_items.shape}")

def handle_dataframes():
    """
    this function is responsible for managing all the files
    in items: sorts and removes duplicated and valueless information
    in costumers: sorts and removes duplicated and valueless information
    in orders: updates the data according to cleaned costumers
    in order_items: updates the data according to cleaned items
    """
    print(f"\n======== Data - Processing ========\n")

    #works on a copy
    items = pd.read_csv("items.csv").copy()
    order_items = pd.read_csv("order_items.csv").copy()
    orders = pd.read_csv("orders.csv").copy()
    customers = pd.read_csv("customers.csv").copy()

    #sort the items so the rows with the brands (not None) will appear first
    items.sort_values("item_brand", na_position="last", inplace=True)

    #mapping which items will be removed and which will remain
    id_map = {}
    for name, group in items.groupby("item_name"):
        if len(group) >1:
            sorted_= group.sort_values("item_brand", na_position="last")
            keep_id = sorted_.iloc[0]['id']
            for removed_id in sorted_.iloc[1:]['id']:
                id_map[removed_id] = keep_id
    print(f"\n----> mapped items: \n{id_map}")
    
    #dealing with order_item before final exclude
    order_items['item_id'] = order_items['item_id'].replace(id_map)
    items = items[~items['id'].isin(id_map.keys())].reset_index(drop=True)
    print(f"----> in: items, remained after sorting: {len(items)}")

    
    #adding a data key showing how many calid cells there are for rich-info customers identification
    customers['_info_count'] = customers.notna().sum(axis=1)
    #make the data-rich customers appear first
    customers.sort_values("_info_count",ascending=False, inplace=True)
    
    customers_id_mapping = {}
    for email, group in customers.groupby("email"):
        if len(group) >1:
            sorted_ = group.sort_values('_info_count',ascending=False)
            keep_id = sorted_.iloc[0]['id']
            for removed_id in sorted_.iloc[1:]['id']:
                customers_id_mapping[removed_id] = keep_id
    print(f"----> mapped customers: \n{customers_id_mapping}")

    #dealing with the orders before final exclude
    orders['customer_id'] = orders['customer_id'].replace(customers_id_mapping)
    customers = customers[~customers['id'].isin(customers_id_mapping.keys())].reset_index(drop=True)

    #droping the added column
    customers = customers.drop(columns=['_info_count']).reset_index(drop=True)
    print(f"----> in: customers, remained after sorting: {len(customers)}")

    #Showing Missing Percentages:
    missing_percentage(items, 'Items')
    missing_percentage(order_items,'Order Items')
    missing_percentage(orders,"Orders")
    missing_percentage(customers,"Customers")
    print()

    #handeling threshold data of 5% in customers + sync in orders
    customers = handle_missing(customers, mandatory_cols=['id', 'first_name', 'last_name', 'email','joining_date'])
    items = handle_missing(items, mandatory_cols=['id', 'item_name', 'item_price'], stock_tracking=True)
    orders = handle_missing(orders, mandatory_cols=['order_id', 'customer_id', 'order_date'])

    print(f"\n====[ Data Prep Has Ended Successfully ]====\n")
    print(f"customers: {len(customers)}  |  items: {len(items)}  |  order_items: {len(order_items)}  |  orders: {len(orders)}")

    print("[returned order: items - orders - oreder_items - customers]")
    return items, orders, order_items ,customers

def missing_percentage(df,name):
    """
    this function will help determine the percentage of null and missing values in the file
    """
    total = len(df)
    result = (df.isna().sum()/total*100).round(2)
    print(f"\n|--- {name} missing percentage ---|")
    print(result[result>0])

def handle_missing(df, mandatory_cols, stock_tracking=False):
    """
    this func deals with missing values in the dataframe.
    by implying friendly values for Null cells and removing unnecessary cells
    """
    df = df.dropna(subset=mandatory_cols).reset_index(drop=True)

    if stock_tracking:
        df['_quantity_null'] = False

    for col in df.columns:
        if col.startswith('_'): continue
        percent = df[col].isna().sum() / len(df) * 100
        if percent == 0: continue
        if percent > 4.9:
            try:
                if stock_tracking and col == 'stock_quantity':
                    df.loc[df[col].isna(), '_quantity_null'] = True
                df[col] = df[col].fillna(df[col].median())
            except TypeError:
                df[col] = df[col].fillna('Unknown')
            print(f"----> Filled 'Unknown' To: '{col}' (missing {percent:.1f}%)")
        else:
            before = len(df)
            df = df.dropna(subset=[col]).reset_index(drop=True)
            print(f"----> Dropped {before - len(df)} rows from: '{col}' (missing {percent:.1f}%)")
    return df

def count_gender(df):
    """
    Q.1: a - plot chart of genders by their count
    """
    gender_map = df.groupby('gender')['id'].count().reset_index()
    gender_map.columns = ['gender','count']
    print(f"\n\n----> mapped customers by gender:\n{gender_map}")

    plt.bar(gender_map['gender'], gender_map['count'],color='blue')
    plt.title('Gender Distribution By Total Amount')
    plt.xlabel('Gender')
    plt.ylabel('Count')
    plt.xticks(rotation=30,fontsize=8)
    plt.grid(color='black', linestyle='--', linewidth=0.1)
    for x,y in zip(gender_map['gender'], gender_map['count']):
        plt.text(x,y,f"{y}",ha='center',va='bottom')
    plt.show()
    print(f"[gender count chart]")

def age_histogram(df):
    plt.title('Age Histogram')
    plt.hist(df['age'], bins=20,color='darkviolet',edgecolor='white',linewidth=1)
    plt.xlabel('Age')
    plt.ylabel('Amount [People]')
    plt.xticks(rotation=90,fontsize=8)
    plt.grid(color='black', linestyle='--', linewidth=0.1)
    print("\n[age histogram]")
    plt.show()


def sort_joins_by_year(df):
    """
    work on dataframe to find the most joined year.
    if caught => returns dataframe ready for pattern finding
    """
    df['joining_date'] = pd.to_datetime(df['joining_date'],errors='coerce')
    df['join_year'] = df['joining_date'].dt.year

    year_join_map = df.groupby('join_year')['id'].count().reset_index()
    year_join_map.columns = ['join_year','count']
    best = year_join_map.max()
    print(f"\n----> Most Joined: {best['count']} In Year:{best['join_year']}")
    # print(year_join_map) #for expanded map
    return year_join_map

def find_trend_in_year(df):
    year_join_map = df
    # year_join_map = sort_joins_by_year(df)

    plt.title('Joining By Years')
    plt.xlabel('Year')
    plt.ylabel('People Joined')
    plt.xticks(year_join_map['join_year'],fontsize=12)
    plt.grid(color='black', linestyle='--', linewidth=0.1)
    plt.plot(year_join_map['join_year'], year_join_map['count'],marker='o' ,color='blue')
    for x,y in zip(year_join_map['join_year'], year_join_map['count']):
        plt.text(x,y+1,f"({x},{y})",size=8)

    major_diff = year_join_map.diff().dropna()
    if all(major_diff>0):
        print("   ----> Major Trend In Years Range: Increase")
        plt.title('OverAll: Increasing',loc='left',size=10)
    elif all(major_diff<0):
        print("   ----> Major Trend In Years Range: Decrease")
        plt.title('OverAll: Decreasing',loc='left',size=10)
    else:
        print("   ----> Major Trend In Years Range: Uncertain")
        plt.title('OverAll: Uncertain',loc='left',size=10)
    print("[Year Trend Chart]")
    plt.show()


def find_trend_in_month(df):
    #data frames manipulation for extracting relevant data
    df['joining_date']= pd.to_datetime(df['joining_date'],errors='coerce')
    df['join_year'] = df['joining_date'].dt.year
    df['join_month'] = df['joining_date'].dt.month

    #df that's regard to the specific relevant data (year_month_joins)
    month_year_map = df.groupby(['join_year','join_month'])['id'].count().reset_index()
    month_year_map.columns = ['join_year','join_month','count']

    #data frame that's regard to the sum of repeated months
    months_total = month_year_map.groupby('join_month')['count'].sum().reset_index()
    months_total.columns = ['join_month','total_count']

    #data frames that's regard to the avg's of repeated months
    months_avg = month_year_map.groupby('join_month')['count'].mean().reset_index()
    months_avg.columns = ['join_month','avg_count']

    best_map = months_total.loc[months_total['total_count'].idxmax()]
    # best_month = int(best_map['join_month'])
    # best_num = int(best_map['total_count'])
    print(f"\n----> Best Month: {best_map['join_month']}   With Peak Count Of: {best_map['total_count']} Newcomers")

    # start visual data plotting

    # plot:
    fig, (main_chart,sub_chart) = plt.subplots(1,2,figsize=(10,3))
    main_chart.set_title('Month - Joining (2020-2022)')
    main_chart.set_xlabel('Month')
    main_chart.set_ylabel('People',rotation=90)
    main_chart.grid(color='black', linestyle='--', linewidth=0.1)
    main_chart.set_xticks(range(1,13),labels=month_labels,fontsize=8)
    sub_chart.set_title('Months - Statistics')
    sub_chart.set_xlabel('Month')
    sub_chart.set_ylabel('People',rotation=90)
    sub_chart.grid(color='black', linestyle='--', linewidth=0.1)
    sub_chart.set_xticks(range(1,13),labels=month_labels,fontsize=8)


    # plot each year individually
    years = month_year_map['join_year'].unique()
    bar_width = 0.8 / len(years)  # divide space evenly between years

    for year, group in month_year_map.groupby('join_year'):
        ofset = list(years).index(year)
        x_positions = group['join_month'] + (ofset * bar_width) - (bar_width * len(years) / 2)
        main_chart.bar(x_positions, group['count'], width=bar_width, label=str(year))
        # main_chart.text(x_positions.iloc[-1], group.iloc[-1]['count'], f"{year}", size=7, color=colors[c], va='bottom',
        #                 ha='center')
    main_chart.legend(fontsize=8,bbox_to_anchor=(-.1,1))

    # labels month's overall sums and avg lines
    sub_chart.bar(months_total['join_month'], months_total['total_count'])
    sub_chart.text(months_total.iloc[-1]['join_month'],months_total.iloc[-1]['total_count'],f"────── Sum",size=8,color='black',va='center')
    for x, y in zip(months_total['join_month'], months_total['total_count']):
        sub_chart.text(x, y + 1, f"({y})", color='black', size=8, va='center',ha='center')

    sub_chart.bar(months_avg['join_month'],months_avg['avg_count'])
    sub_chart.text(months_avg.iloc[-1]['join_month'],months_avg.iloc[-1]['avg_count'],f"────── AVG",size=8,color='black',va='center')
    for x,y in zip(months_avg['join_month'], months_avg['avg_count']):
        sub_chart.text(x,y +1,f"({y:.1f})",color='black', size=8, va='center',ha='center')


    # quarterly window for highest joining customers:
    mnths = months_avg['join_month'].tolist() #12 months - list
    circular_calender = mnths[-2:] + mnths + mnths[:2] # nov->dec->jan|dec->jan->feb

    best_sum,best_start = 0,0

    for i in range(len(mnths)):
        window_sum = sum(circular_calender[i:i+3])
        if best_sum < window_sum:
            best_sum = window_sum
            best_start = i+ 1 #for ture month number
    window = [(best_start -1 + ofset) %12 +1 for ofset in range(3)]
    #this returns the 3 months that theis avg yields the highest value
    print(f"----> Best Quarter of year is: {[calendar.month_name[w] for w in window]}")
    print(f"\n[monthly Data Charts]")
    plt.show()


def sort_items_category(df):
    """
    count items by category, then plot pie chart
    """
    category_map = df.groupby('item_category')['id'].count().reset_index()
    category_map.columns = ['item_category','count']
    print(f"----> Categories Map: \n{category_map}")

    plt.title('Items - Categories Map')
    plt.pie(category_map['count'],labels=category_map['item_category'],
            autopct='%1.1f%%', pctdistance=0.8,labeldistance=1.1, startangle=0,
            wedgeprops={'linewidth':0.8, 'edgecolor':'white'},
            textprops={'size':8,'color':'black'})
    print(f"[showing items pie chart]\n")
    plt.show()

def stock_exceptions(df):
    """
    new dataframe that contains the most/least stocked item. ignore if quantity default 'Unknown'
    shows the mean quantity for all real-data items in stock
    """
    stock = df[df['_quantity_null'] == False]
    stock = stock.sort_values(by=['stock_quantity'], ascending=False)
    items = [stock.iloc[0],stock.iloc[-1]]

    exceptions = pd.DataFrame(items)[['id', 'item_name', 'item_category', 'item_price',
                                           'stock_quantity','item_brand','item_availability']]
    exceptions.index = ['Highest quantity', 'Lowest quantity']
    for index, row in exceptions.iterrows():
        print(f"----> Stock Exception: \n{row}\n")

    print(f"\n----> Average Quantity For All Items In Stock (Real Data Only)\n     {stock['stock_quantity'].mean(): .2f}\n")
    return exceptions

def chart_customers_frequency(df):
    """
    show num of customers by their ordering frequency
    """
    order_pr_customer = df.groupby('customer_id')['order_id'].count()
    purchase_freq = order_pr_customer.value_counts().sort_index().reset_index()
    purchase_freq.columns = ['orders_made','customers_count']
    print(f"----> Customer Frequency Show: \n{purchase_freq}")

    plt.title('Customers Order Frequency')
    plt.xlabel('Customers')
    plt.ylabel('Number Of Orders')
    plt.grid(color='black', linestyle='--', linewidth=0.1)
    plt.bar(purchase_freq['orders_made'], purchase_freq['customers_count'],linewidth=0.1)
    for x,y in zip(purchase_freq['orders_made'], purchase_freq['customers_count']):
        plt.text(x, y, f"({y})",color='black', size=8, va='bottom',ha='center')

    print(f"\n[orders frequency data chart]")
    plt.show()

def top_ordering_customers(df,customers):
    df =(df.groupby('customer_id')['order_id'].count().reset_index()
           .sort_values(by=['order_id'],ascending=False).head(5))
    df.columns =['customer_id','order_count']
    # print(df)
    top5 = df.merge(customers[['id','first_name','last_name']],how='left',right_on='id',left_on='customer_id')
    top5 = top5[['customer_id', 'first_name', 'last_name', 'order_count']]
    display(top5)

def payment_distribution(df):
    payment_map = df.groupby('payment_method')['order_id'].count().reset_index()
    payment_map.columns = ['payment_method','count']
    print(f"\n----> Payment Distribution: \n{payment_map}")

    plt.title('Payment Method Distribution')
    plt.pie(payment_map['count'],labels=payment_map['payment_method'],autopct='%1.1f%%',
            pctdistance=0.5,labeldistance=1.1, startangle=0,
            wedgeprops={'linewidth':0.8, 'edgecolor':'white'},
            textprops={'size':10,'color':'black'})
    print(f"[showing payments pie chart]")
    plt.show()

def alter_orders(order_items,items):
    """
    this adds a total price column to orders
    """
    df = order_items.merge(items[['id','item_price']],
                           how='left',right_on='id',left_on='item_id')
    df['item_total'] = df['item_price']*df['quantity']
    order_totals = df.groupby('order_id')['item_total'].sum().reset_index()
    order_totals.columns = ['order_id','total_price']
    return order_totals

def orders_statistic(df):
    """
    shows most/least expensive orders, avrage value for
    """
    max = df['total_price'].max()
    min = df['total_price'].min()
    mean = df['total_price'].mean()
    print(f"----> Orders Statistic: \nHighest Price: {max:.2f}\nLowest Price: {min:.2f}\nAverage Price: {mean:.2f}\n")

def delivery_time_item_correlation(order_items,orders):
    """
    check if ordered items amount in order effects the delivery time
    """
    #group to order - total quantity
    items_in_order = order_items.groupby('order_id')['quantity'].sum().reset_index()
    items_in_order.columns = ['order_id','quantity']

    corr_map = orders[['order_id','delivery_days']].merge(items_in_order,on='order_id',how='inner')

    #find correlation
    correlation = corr_map['quantity'].corr(corr_map['delivery_days'])
    print(f"\nItems - Delivery Time Correlation: {correlation:.3f}")

    plt.figure(figsize=(8,5))
    plt.title('Items - Delivery Time Correlation',loc='left')
    plt.title(f'c= {correlation:.4f}',loc='right',size=10)
    plt.scatter(corr_map['quantity'],corr_map['delivery_days'],color='brown')
    plt.xlabel('Quantity')
    plt.ylabel('Delivery Time')
    plt.xticks(range(35),size=8)
    plt.yticks(range(8),size=8)
    plt.grid(color='black', linestyle='--', linewidth=0.1)

    if abs(correlation) <0.2:
        print("Weak Correlation: Delivery Time Is Not Effected By Items Quantity in Order.")
    elif correlation > 0:
        print("Correlation Is Positive: The Delivry Time Tend To Be Longer As More Items Ordered")
    else:
        print("Negative Correlation: Unusual Pattern - Bigger Orders tend To Be Delivered Sooner.")
    print("[showing scatter data]")
    plt.show()

def ghost_customers(orders,customers):
    """
    customers who never ordered
    """
    has_ordered = orders['customer_id'].unique()
    never_ordered = customers[~customers['id'].isin(has_ordered)]
    print(f"\n----> Ghost Custom Orders: \n----> {len(never_ordered)}")

def least_wanted_items(order_items,items):
    """
    gets the least wanted items from orders
    """
    df = order_items.groupby('item_id')['quantity'].sum().reset_index()
    df.columns = ['item_id','quantity']

    items_ordered = items[['id','item_name']].merge(df,left_on='id',right_on='item_id',how='left')
    items_ordered['quantity'] = items_ordered['quantity'].fillna(0)

    least5 = items_ordered.sort_values('quantity').head(5)[['id','item_name','quantity']]
    print(f"\n{least5}\n")

def useful_source(customers,orders,source :str | None = 'WEBSITE',date: str | None= '2023-08-01',nationality :str | None = 'United States'):
    """
    check if the source given was useful, based on date specified (default: 2023-02-25 = Aug '23)
    """
    date = pd.to_datetime(date)
    orders['order_date'] = pd.to_datetime(orders['order_date'])
    #make a map of orders by nation and source
    order_nat_map = orders.merge(customers[['id', 'nationallity']],left_on='customer_id', right_on='id', how='left')

    nat_src_filtered = order_nat_map[
        (order_nat_map['nationallity'].str.upper() == nationality.upper()) &
        (order_nat_map['order_source'].str.upper() == source.upper())
        ].copy()
    nat_src_filtered['month'] = nat_src_filtered['order_date'].dt.to_period('M')

    mntly_nat_src = nat_src_filtered.groupby('month')['order_source'].count().reset_index()
    mntly_nat_src.columns = ['month','orders']
    print(f"\n----> Check Efficiency To Source: \n{mntly_nat_src.to_string()}")

    priorto_date = nat_src_filtered[nat_src_filtered['order_date'] < date]
    laterto_date = nat_src_filtered[nat_src_filtered['order_date'] >= date]
    months_pre = priorto_date['order_date'].dt.to_period('M').nunique()
    month_post = laterto_date['order_date'].dt.to_period('M').nunique()

    pre_avg = len(priorto_date) / months_pre if months_pre > 0 else 0
    post_avg = len(laterto_date) / month_post if month_post > 0 else 0

    if pre_avg > post_avg:
        print(f"\n----> {nationality}'s {source.lower()} Campaign Was Not Effective:\n----> [Pre Campaign: {pre_avg:.1f} (order/month) > Post Campaign: {post_avg:.1f} (order/month)] ")
    elif pre_avg < post_avg:
        print(f"\n----> {nationality}'s {source.lower()} Campaign Was Effective:\n----> [Post Campaign: {post_avg:.1f} (order/month) > Pre Campaign: {pre_avg:.1f} (order/month)] ")
    else: print(f"----> {nationality}'s {source.lower()} Data Insufficient To Determine Effectiveness ")

    plt.figure(figsize=(8,6))
    plt.title(f"{nationality}'s {source.lower()} Orders Per Month")
    plt.xlabel('Month')
    plt.ylabel('Orders',rotation=0,loc='top')
    plt.xticks(rotation=30)
    plt.grid(which='major', linestyle='-', linewidth='0.5')
    plt.bar(mntly_nat_src['month'].astype(str), mntly_nat_src['orders'],color='royalblue')
    plt.axvline(x=mntly_nat_src[mntly_nat_src['month'].astype(str) == '2023-08'].index[0],
                color='red', linestyle=':', label='Campaign Start (Aug 2023)')
    plt.legend()
    plt.show()

def useful_payment(customers,orders,payment:str | None="cash", date:str | None='2023-08-01'):
    """
    check if the payment given was useful
    """
    date = pd.to_datetime(date)
    orders['order_date'] = pd.to_datetime(orders['order_date'], errors='coerce')
    orders['month_period'] = orders['order_date'].dt.to_period('M')
    gift_orders = orders[orders['payment_method'].str.upper() == payment.upper()].copy()
    aug_gift = gift_orders.groupby('month_period').agg(order_count=('order_id', 'count'), total_revenue=('total_price','sum')).reset_index()
    aug_gift.columns = ['month','gift card orders','revenue']
    print(f"\n{aug_gift.to_string()}")

    fig, axes = plt.subplots(1,2,figsize=(8,5))
    axes[0].bar(aug_gift['month'].astype(str), aug_gift['gift card orders'],color='gold')
    axes[0].set_title('Gift Card Orders per Month')
    axes[0].set_xlabel('Month',rotation=30)
    axes[0].set_ylabel('Orders')
    axes[0].tick_params(axis='x',size=6,rotation=45)

    plt.subplots_adjust(wspace=0.5)
    axes[1].bar(aug_gift['month'].astype(str), aug_gift['revenue'],color='maroon')
    axes[1].set_title('Gift Card Revenue per Month')
    axes[1].set_xlabel('Month')
    axes[1].set_ylabel('Revenue')
    axes[1].tick_params(axis='x',rotation=45)
    print("[shown revenue data]")
    plt.show()

    aug_gift = gift_orders[gift_orders['order_date'].dt.month == 8]['order_id'].count()
    other_gift = gift_orders[gift_orders['order_date'].dt.month != 8]['order_id'].count()
    avg_other = other_gift / 11
    print(f'\n----> Gift card orders in Aug 2023: {aug_gift}   VS   other months: {avg_other:.1f}')
    if aug_gift > avg_other:
        print('----> August Did Had More Gift Card Orders In Aug 2023: Discount Was Effective')
    else:
        print("----> August Did Not Stand Out: Discount Didn't Had A Big Effect.")



def main():
    load_files()
    items_origin,order_origin,order_item_origin,customers_origin = handle_dataframes()
    items = items_origin.copy()
    orders = order_origin.copy()
    order_items = order_item_origin.copy()
    customers = customers_origin.copy()

    print(f"\n======== Customers - Data ========\n")
    count_gender(customers)
    age_histogram(customers)
    df = sort_joins_by_year(customers)
    find_trend_in_year(df)
    find_trend_in_month(customers)

    print(f"\n======== Items - Data ========\n")
    sort_items_category(items)
    exception_items = stock_exceptions(items)

    print(f"\n======== Orders - Data ========\n")
    chart_customers_frequency(orders)
    top_ordering_customers(orders,customers)
    payment_distribution(orders)

    print(f"\n======== All Sets - Data ========\n")
    totals = alter_orders(order_items,items)
    orders = orders.merge(totals,on='order_id',how='left')
    orders['total_price'] = orders['total_price'].fillna(0)
    # for index, row in orders.iterrows():
    #     print(f"----> New Data Frame (orders): \n{row[['order_id','total_price']]}\n")
    orders_statistic(orders)
    delivery_time_item_correlation(order_items,orders)
    ghost_customers(orders,customers)
    least_wanted_items(order_items,items)
    useful_source(customers,orders)
    useful_payment(customers,orders,"gift_card")


if __name__ == "__main__":
    main()