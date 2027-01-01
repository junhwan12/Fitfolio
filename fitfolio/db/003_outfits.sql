CREATE TABLE outfits (
  id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  outer_id integer REFERENCES clothes (id),
  top_id integer NOT NULL REFERENCES clothes (id),
  bottom_id integer NOT NULL REFERENCES clothes (id),
  shoes_id integer NOT NULL REFERENCES clothes (id),
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE NULLS NOT DISTINCT (outer_id, top_id, bottom_id, shoes_id)
);

CREATE TABLE wears (
  worn_on date PRIMARY KEY,
  outer_id integer REFERENCES clothes (id),
  top_id integer NOT NULL REFERENCES clothes (id),
  bottom_id integer NOT NULL REFERENCES clothes (id),
  shoes_id integer NOT NULL REFERENCES clothes (id)
);

