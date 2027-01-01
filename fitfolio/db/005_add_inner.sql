ALTER TABLE outfits
  ADD COLUMN inner_id integer REFERENCES clothes (id),
  DROP CONSTRAINT outfits_outer_id_top_id_bottom_id_shoes_id_key,
  ADD UNIQUE NULLS NOT DISTINCT (outer_id, inner_id, top_id, bottom_id, shoes_id);

ALTER TABLE wears
  ADD COLUMN inner_id integer REFERENCES clothes (id);
