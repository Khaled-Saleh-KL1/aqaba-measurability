"""Pixel masking. **Owner: Dev B.**

Fill this in:

    flags.py   quality_mask(ds, flags)            -> True = keep    task B1
    land.py    land_buffer_mask(ds, buffer_km)    -> True = keep    task B1
    depth.py   depth_mask(ds, min_depth_m)        -> True = keep    task B1

Two rules that are not stylistic:

* **True means keep**, in all three, consistently. Mixed conventions combined with a
  logical AND produce plausible-looking wrong answers.
* **Buffers are specified in kilometres, never pixels.** Our sensors span 0.3 km to 4 km
  (see :data:`aqaba_chl.config.SENSOR_PIXEL_KM`), so a 3-pixel buffer is 0.9 km on OLCI
  and 12 km on MODIS — wider than the basin itself.
"""
