import select
import sys
import time
from contextlib import closing

import psycopg2

from config.database import POSTGRES


def process_pending(connection):
    while True:
        with connection.cursor() as cursor:
            cursor.execute("""
                WITH pending AS (
                    SELECT movement_id
                    FROM public.warehouse_movement_event
                    WHERE processed_at IS NULL
                    ORDER BY movement_id
                    LIMIT 100
                    FOR UPDATE SKIP LOCKED
                )
                UPDATE public.warehouse_movement_event AS event
                SET processed_at = statement_timestamp()
                FROM pending
                JOIN public.warehouse_stockmovement AS movement ON movement.id = pending.movement_id
                WHERE event.movement_id = pending.movement_id
                RETURNING event.movement_id, movement.movement_type, movement.quantity,
                          movement.product_id, movement.warehouse_id
            """)
            movements = cursor.fetchall()
        if not movements:
            return

        for movement_id, kind, quantity, product_id, warehouse_id in movements:
            print(
                f'Обработано движение {movement_id}: {kind}, количество {quantity}, '
                f'товар {product_id}, склад {warehouse_id}',
                flush=True,
            )


def main():
    while True:
        try:
            with closing(psycopg2.connect(**POSTGRES, connect_timeout=5)) as connection:
                connection.autocommit = True
                with connection.cursor() as cursor:
                    cursor.execute('LISTEN warehouse_stock_movement')
                print('Ожидание событий на канале warehouse_stock_movement', flush=True)

                while True:
                    connection.notifies.clear()
                    process_pending(connection)
                    if not connection.notifies and select.select([connection], [], [], 5)[0]:
                        connection.poll()
        except psycopg2.OperationalError as error:
            print(f'Связь с PostgreSQL прервана: {error}. Повтор через 2 секунды.', file=sys.stderr, flush=True)
            time.sleep(2)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        pass
