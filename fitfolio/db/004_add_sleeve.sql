ALTER TABLE clothes
  ADD COLUMN sleeve text CHECK (sleeve IN ('민소매', '반팔', '긴팔'));
