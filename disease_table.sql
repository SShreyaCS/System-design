CREATE TABLE disease_prediction (
    id UUID PRIMARY KEY,
    image_path TEXT,
    prediction_detail TEXT,
    healthy BOOLEAN
);