ALTER TABLE outfit_items
  DROP CONSTRAINT outfit_items_pkey,
  ADD PRIMARY KEY (outfit_id, slot),
  ADD UNIQUE (outfit_id, clothes_id);

ALTER TABLE wear_items
  DROP CONSTRAINT wear_items_pkey,
  ADD PRIMARY KEY (worn_on, slot),
  ADD UNIQUE (worn_on, clothes_id);

