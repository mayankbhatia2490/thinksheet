"""Change a child's PIN. Run it yourself: docker exec -it thinksheet python set_pin.py"""
import getpass, os
import server


def set_pin(name, pin):
    if not (len(pin) == 4 and pin.isdigit()): raise ValueError('PIN must be 4 digits.')
    salt = os.urandom(16); c = server.db()
    try:
        changed = c.execute('update kids set salt=?, pin=? where name=?', (salt, server.pin_hash(pin, salt), name)).rowcount
        c.commit()
    finally: c.close()
    if not changed: raise ValueError('Unknown name.')


if __name__ == '__main__':
    c = server.db(); names = [r[0] for r in c.execute('select name from kids order by age')]; c.close()
    for name in names:
        while True:
            pin = getpass.getpass(f'New 4-digit PIN for {name} (just Enter keeps the old one): ')
            if not pin: print('Kept.'); break
            try: set_pin(name, pin); print('Changed.'); break
            except ValueError as e: print(e)
