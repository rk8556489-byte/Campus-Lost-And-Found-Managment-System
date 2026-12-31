from datetime import date, timedelta
from database import Database

def add_sample_data(db=None):
    db = db or Database()
    if db.get_items():
        return False
    today = date.today()
    samples = [
        ("lost","Black Wallet","Accessories","Black leather wallet with student card and bank cards","University Library",today,"Ali Khan","ali@example.com"),
        ("found","Wallet","Accessories","Black wallet found beside the library reading area","University Library",today,"Sara Ahmed","sara@example.com"),
        ("lost","Blue Water Bottle","Personal Items","Blue steel water bottle with a silver cap","Computer Lab",today-timedelta(days=1),"Hamza Noor","hamza@example.com"),
        ("found","Steel Bottle","Personal Items","Blue metal bottle with silver lid found in lab","Computer Lab",today,"Ayesha Malik","ayesha@example.com"),
        ("lost","USB Drive","Electronics","Small red 32GB USB flash drive","Lecture Hall 2",today-timedelta(days=3),"Usman Ali","usman@example.com"),
        ("found","Red USB","Electronics","Red USB flash drive found near front desk","Main Reception",today-timedelta(days=2),"Maryam Shah","maryam@example.com"),
        ("lost","Notebook","Stationery","Green spiral notebook containing programming notes","Cafeteria",today-timedelta(days=5),"Bilal Khan","bilal@example.com"),
        ("found","Black Umbrella","Personal Items","Large black folding umbrella","Sports Complex",today-timedelta(days=1),"Noor Fatima","noor@example.com"),
        ("lost","Earbuds Case","Electronics","White wireless earbuds charging case","Cafeteria",today-timedelta(days=2),"Ahmed Raza","ahmed@example.com"),
        ("found","Student ID Card","Documents","Student identification card found outside admin block","Admin Block",today,"Hira Iqbal","hira@example.com"),
    ]
    for typ,title,cat,desc,loc,dt,name,contact in samples:
        db.add_item({
            "report_type": typ, "title": title, "category": cat,
            "description": desc, "location": loc,
            "report_date": dt.strftime("%Y-%m-%d"),
            "contact_name": name, "contact_info": contact
        })
    return True
