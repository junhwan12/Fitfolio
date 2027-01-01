CREATE TABLE outfit_items (
  outfit_id integer REFERENCES outfits (id) ON DELETE CASCADE,
  slot text CHECK (slot IN ('outer', 'inner', 'top', 'bottom', 'shoes')),
  clothes_id integer NOT NULL REFERENCES clothes (id),
  PRIMARY KEY (outfit_id, clothes_id),
  UNIQUE (outfit_id, clothes_id)
);

CREATE TABLE wear_items (
  worn_on date,
  slot text CHECK (slot IN ('outer', 'inner', 'top', 'bottom', 'shoes')),
  clothes_id integer NOT NULL REFERENCES clothes (id),
  PRIMARY KEY (worn_on, clothes_id),
  UNIQUE (worn_on, clothes_id)
);

INSERT INTO outfit_items
SELECT id, 'outer', outer_id FROM outfits WHERE outer_id IS NOT NULL
UNION ALL SELECT id, 'inner', inner_id FROM outfits WHERE inner_id IS NOT NULL
UNION ALL SELECT id, 'top', top_id FROM outfits
UNION ALL SELECT id, 'bottom', bottom_id FROM outfits
UNION ALL SELECT id, 'shoes', shoes_id FROM outfits;

INSERT INTO wear_items
SELECT worn_on, 'outer', outer_id FROM wears WHERE outer_id IS NOT NULL
UNION ALL SELECT worn_on, 'inner', inner_id FROM wears WHERE inner_id IS NOT NULL
UNION ALL SELECT worn_on, 'top', top_id FROM wears
UNION ALL SELECT worn_on, 'bottom', bottom_id FROM wears
UNION ALL SELECT worn_on, 'shoes', shoes_id FROM wears;

ALTER TABLE outfits
  DROP COLUMN outer_id,
  DROP COLUMN inner_id,
  DROP COLUMN top_id,
  DROP COLUMN bottom_id,
  DROP COLUMN shoes_id;

DROP TABLE wears;
