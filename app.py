from flask import Flask, request, jsonify, render_template
from pymongo import MongoClient
from datetime import datetime
from dotenv import load_dotenv
import os

app = Flask(__name__)

MONGO_URI = os.getenv("MONGO_URI")
client = MongoClient(MONGO_URI)
db = client[os.getenv("DB_NAME")]

users = db["users"]
products = db["products"]
logs = db["logs"]

# 🧠 Variabel global
selected_produk = ""
last_status = {"status": ""}


# ================================
# 🟢 HALAMAN WEB USER
# ================================
@app.route("/")
def index():
    return render_template("index.html")


# ================================
# 🟡 PILIH PRODUK (DARI WEB)
# ================================
@app.route("/pilih_produk", methods=["POST"])
def pilih_produk():
    global selected_produk, last_status

    data = request.json
    selected_produk = data.get("produk")

    last_status = {"status": "MENUNGGU"}

    return jsonify({"message": "Produk dipilih"})


# ================================
# 🔵 CEK STATUS (UNTUK WEB)
# ================================
@app.route("/cek_status")
def cek_status():
    return jsonify(last_status)


# ================================
# 🔴 TRANSAKSI (DARI ESP32)
# ================================
@app.route("/transaksi", methods=["POST"])
def transaksi():
    global selected_produk, last_status

    data = request.json
    uid = data.get("uid")

    if not uid:
        return jsonify({"status": "ERROR", "message": "UID tidak ada"}), 400

    if selected_produk == "":
        return jsonify({"status": "ERROR", "message": "Belum pilih produk"}), 400

    uid = uid.upper()

    # 🔍 cek user
    user = users.find_one({"_id": uid})

    if user:
        # 🔍 cek produk
        item = products.find_one({"nama": selected_produk})

        if not item:
            return jsonify({"status": "ERROR", "message": "Produk tidak ditemukan"}), 404

        # 📝 simpan log berhasil
        logs.insert_one({
            "nama": user["nama"],
            "uid": uid,
            "produk": selected_produk,
            "waktu": datetime.now(),
            "status": "Berhasil"
        })

        # update status ke web
        last_status = {"status": "OK"}

        arah = item["posisi"]

        # reset produk
        selected_produk = ""

        return jsonify({
            "status": "OK",
            "arah": arah
        })

    else:
        # 📝 log gagal
        logs.insert_one({
            "nama": "Unknown",
            "uid": uid,
            "produk": selected_produk,
            "waktu": datetime.now(),
            "status": "Gagal"
        })

        last_status = {"status": "FAIL"}
        selected_produk = ""

        return jsonify({"status": "FAIL"})


# ================================
# 🚀 RUN
# ================================
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)