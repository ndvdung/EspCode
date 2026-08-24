import gc

gc.collect()

print("Free memory:", gc.mem_free())
print("Used memory:", gc.mem_alloc())
