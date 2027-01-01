ALTER TABLE clothes
  ADD COLUMN cutout text,
  ADD COLUMN use_cutout boolean NOT NULL DEFAULT true;
