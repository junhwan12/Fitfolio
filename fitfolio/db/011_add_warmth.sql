ALTER TABLE clothes
  ADD COLUMN warmth integer CHECK (warmth BETWEEN 1 AND 3);
