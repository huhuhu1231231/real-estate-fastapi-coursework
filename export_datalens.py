
import csv

from app import create_app
from app.models import Property

app = create_app()

with app.app_context():
    with open(
        "properties_datalens.csv",
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:
        writer = csv.writer(file)

        writer.writerow([
            "id", "title", "city", "price",
            "rooms", "area", "property_type",
            "status", "created_at"
        ])

        properties = Property.query.order_by(Property.id).yield_per(500)

        for p in properties:
            writer.writerow([
                p.id,
                p.title,
                p.city,
                str(p.price),
                p.rooms,
                str(p.area),
                p.property_type,
                p.status,
                p.created_at.isoformat() if p.created_at else ""
            ])

    print(f"Экспортировано объектов: {Property.query.count()}")
