CREATE TABLE tryons (
  id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  status text NOT NULL DEFAULT 'waiting'
    CHECK (status IN ('waiting', 'working', 'done', 'failed')),
  changed_at timestamptz NOT NULL DEFAULT now(),
  photo text
);

CREATE TABLE tryon_items (
  tryon_id integer REFERENCES tryons (id) ON DELETE CASCADE,
  slot text CHECK (slot IN ('outer', 'inner', 'top', 'bottom', 'shoes')),
  clothes_id integer NOT NULL REFERENCES clothes (id),
  PRIMARY KEY (tryon_id, slot),
  UNIQUE (tryon_id, clothes_id)
);
