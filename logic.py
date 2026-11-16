from datetime import date, timedelta
from collections import Counter
from html import escape

from js import document
from pyodide.ffi import create_proxy

MENU = {
  "Chicken Shawarma":{"price":10,"stock":30},
  "Alfredo Pasta Cup":{"price":12,"stock":25},
  "Fresh Orange Juice":{"price":5,"stock":35},
  "Healthy Fruit Box":{"price":6,"stock":25}
}

orders = []
stock_changes = []
event_proxies = []
next_order_id = 1


def school_days(start_date,number=20):
  days=[]
  current= start_date
  
  while len(days) < number:
    if current.weekday() < 5:
      days.append(current)
    current += timedelta(days=1)
  return days

def date_from_text(value):
  return date.fromisoformat(value)

def booked_quantity(meal,booking_date):
  total=0
  for order in orders:
    if order["meal"] == meal:
      if booking_date in order["dates"]:
        total += order["quantity"]
  return total

def prepared_quantity(meal):
  return MENU[meal]["stock"]

def available_quantity(meal,booking_date):
  return prepared_quantity(meal)-booked_quantity(meal,booking_date)

def place_order(data):
  global next_order_id

  student = data["student"].strip()
  class_sec = data["class_sec"].strip()
  meal = data["meal"]
  quantity = int(data["quantity"])
  booking_type = data["booking_type"]
  if booking_type not in ["single","monthly"]:
    raise ValueError("Please select a valid booking type")
  order_date = date_from_text(data["order_date"])
  class_drop = data["class_drop"]

  if not student or not class_sec:
    raise ValueError("Please enter your name and class")
    
  if meal not in MENU:
    raise ValueError("Please select a valid meal")
    
  if quantity < 1 or quantity > 10:
    raise ValueError("Quantity must be between 1 and 10")
    
  if order_date < date.today():
    raise ValueError("Please choose today or a future date")
    
  if order_date.weekday() >= 5:
    raise ValueError("Bookings are only available on school days")
    
  if booking_type == "monthly":
    dates = school_days(order_date,20)
    
  else:
    dates = [order_date]

  for day in dates:
    if available_quantity(meal,day) < quantity:
      raise ValueError("Not enough stock available for" + day.strftime("%d %B %Y")+".")
  
  price = MENU[meal]["price"]
  subtotal = price*quantity*len(dates)
  discount = 0

  if booking_type=="monthly":
    discount=subtotal * 0.10

  delivery_fee = 2 if class_drop else 0
  total = subtotal - discount + delivery_fee

  order = {
    "id": next_order_id,
    "student": student,
    "class_sec":class_sec,
    "meal":meal,
    "quantity":quantity,
    "booking_type":booking_type,
    "dates":dates,
    "class_drop":class_drop,
    "subtotal":subtotal,
    "discount":discount,
    "delivery_fee":delivery_fee,
    "total":total
  }

  orders.append(order)
  next_order_id += 1
  return order

def show_receipt(order):
  dates_text = ", ".join(
    day.strftime("%d %b %Y") for day in order["dates"]
  )

  delivery = "Yes" if order["class_drop"] else "No"

  document.getElementById("receipt").innerHTML = f"""
      <h3>Booking Confirmed!</h3>
      <p><b>Order Number:</b> #{order['id']}</p>
      <p><b>Student:</b>{escape(order['student'])}</p>
      <p><b>Class:</b>{escape(order['class_sec'])}</p>
      <p><b>Meal:</b>{escape(order['meal'])}</p>
      <p><b>Quantity:</b>{order['quantity']}</p>
      <p><b>Booking Dates:</b>{dates_text}</p>
      <p><b>Class Drop:</b>{delivery}</p>
      <p><b>Subtotal:</b> AED{order['subtotal']:.2f}</p>
      <p><b>Monthly Discount:</b> AED{order['discount']:.2f}</p>
      <p><b>Delivery Fee:</b> AED{order['delivery_fee']:.2f}</p>
      <h3>Total:AED {order['total']:.2f}</h3>
  """

def order_history():
  area = document.getElementById("orderHistory")

  if not orders:
    area.innerHTML = "<p>No bookings yet</p>"
    return

  result = ""

  for order in reversed(orders):
    result += f"""
        <div class = "order-card">
            <h3>Order #{order['id']}</h3>
            <p><b>Student:</b>{escape(order['student'])}</p>
            <p><b>Class:</b>{escape(order['class_sec'])}</p>
            <p><b>Meal:</b>{escape(order['meal'])}</p>
            <p><b>Quantity:</b>{order['quantity']}</p>
            <p><b>Booking Type:</b>{order['booking_type'].title()}</p>
            <p><b>Number of Days:</b>{len(order['dates'])}</p>
            <p><b>Total:</b> AED {order['total']:.2f}</p>
        </div>
    """
  area.innerHTML = result

def demand_sense():
  area= document.getElementById("demandResult")
  
  if not orders:
    area.innerHTML = "<p>Meal demand will appear after bookings.</p>"
    return
  counts = Counter()

  for order in orders:
    counts[order["meal"]]+= order["quantity"]*len(order["dates"])

  result = "<h4>Most Popular Meals</h4>"

  for meal, amount in counts.most_common():
    result += f"<p>{escape(meal)} :{amount} portions booked</p>"

  area.innerHTML = result

def smart_stock():
  area=document.getElementById("stockList")
  
  date_input = document.getElementById("stockDate").value
  
  if not date_input:
    area.innerHTML = "<p>Select a date to check stock.</p>"
    return
 
  selected_date = date_from_text(date_input)
  result = ""
  
  for meal in MENU:
    available = available_quantity(meal,selected_date)
    result += f"""
        <p><b>{escape(meal)}</b><br>
        Available: {available} portions</p>
    """
  area.innerHTML = result

def update_stock(meal,amount):
  if meal not in MENU:
    return

  MENU[meal]["stock"] += amount
  stock_changes.append({
    "meal ":meal,
    "amount ":amount
  })

def class_drop_report():
  area = document.getElementById("classResult")
  
  deliveries = [order for order in orders if order["class_drop"]]

  if not deliveries:
    area.innerHTML = "<p>No ClassDrop Bookings yet.</p>"
    return

  result=""

  for order in deliveries:
    result += f"""
        <p><b>{escape(order['student'])}</b>
        -Class {escape(order['class_sec'])}
        - {escape(order['meal'])}
        - {order['quantity']} portions</p>
    """
  area.innerHTML = result

def waste_watch():
  area = document.getElementById("wasteResult")
  date_input = document.getElementById("stockDate").value

  if not date_input:
    area.innerHTML = "<p>Select a date to estimate possible leftovers.</p>"
    return
    
  if not orders:
    area.innerHTML="<p>Booking information is needed to estimate possible leftovers.</p>"
    return

  selected_date = date_from_text(date_input)
  result = ""

  for meal in MENU:
    booked = booked_quantity(meal,selected_date)
    prepared = MENU[meal]["stock"]
    difference = prepared - booked
    
    if difference >=0:
      message = str(difference)+"portions not booked"
    else:
      message = "More portions booked than the current stock figure"
    
    result +=f"""
        <p><b>{escape(meal)}</b><br>
        Booked : {booked}<br>
        Stock figure:{prepared}<br>
        {message}</p>
    """
  area.innerHTML = result

def refresh_dashboard():
  smart_stock()
  demand_sense()
  class_drop_report()
  waste_watch()

def handle_order(event):
  event.preventDefault()

  try:
    data={
      "student":document.getElementById("student-name").value,
      "class_sec":document.getElementById("class-sec").value,
      "meal":document.getElementById("meal-select").value,
      "quantity":document.getElementById("quantity-input").value,
      "booking_type":document.getElementById("booking-type").value,
      "order_date":document.getElementById("order-date").value,
      "class_drop":document.getElementById("class-drop").checked
    }

    order=place_order(data)
    
    show_receipt(order)
    order_history()
    refresh_dashboard()

  except Exception as error:
    document.getElementById("receipt").innerHTML = f"""
        <h3>Booking Not Completed</h3>
        <p>{escape(str(error))}</p>
    """

def handle_stock_date(event):
  smart_stock()
  waste_watch()

def make_nav_handler(section_id):
  
  def handle_click(event):
    event.preventDefault()
    section=document.getElementById(section_id)
    
    if section:
      section.scrollIntoView()

  return create_proxy(handle_click)

def setup_navigation():
  links = document.querySelectorAll("nav a")
  
  for link in links:
    section_id = link.getAttribute("href").replace("#","")
    proxy= make_nav_handler(section_id)
    link.addEventListener("click",proxy)
    event_proxies.append(proxy)

def setup_events():
  setup_navigation()
  
  form = document.getElementById("order-form")
  
  if form:
    proxy=create_proxy(handle_order)
    form.addEventListener("submit",proxy)
    event_proxies.append(proxy)
  stock_date = document.getElementById("stockDate")
  
  if stock_date:
    proxy = create_proxy(handle_stock_date)
    stock_date.addEventListener("change",proxy)
    event_proxies.append(proxy)
  order_date=document.getElementById("order-date")
  
  if order_date:
    order_date.min = date.today().isoformat()
  
  order_history()
  refresh_dashboard()

setup_events()