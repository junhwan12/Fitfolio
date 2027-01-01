CREATE TABLE clothes (
  id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  type text NOT NULL CHECK (type IN ('아우터', '상의', '하의', '신발', '잡화')),
  category text NOT NULL,
  fit text,
  color text NOT NULL,
  name text NOT NULL,
  brand text,
  size text,
  price integer CHECK (price >= 0),
  created_at timestamptz NOT NULL DEFAULT now()
);
