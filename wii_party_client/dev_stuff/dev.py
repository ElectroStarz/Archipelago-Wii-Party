import dolphin_memory_engine as dme
dme.hook()

while True:
    try:
        num = dme.read_word(dme.follow_pointers(0x80246810, [0x10, 0x18, 0x00, 0x14, 0x98, 0x1F4]))
        print(num)
    except RuntimeError:
        pass