# Pinspo API Contract

This document outlines the API endpoints for the Pinspo backend. The frontend should mock these responses for parallel development until the backend is fully wired.

## `POST /generate`
Initiates an async job to generate a styled room image and detect hotspots.

**Request Body (`multipart/form-data`)**
- `room_image`: The image file of the user's room/desk.
- `style_reference_image`: The style inspiration image file (e.g., from Pinterest).

**Response (202 Accepted)**
```json
{
  "job_id": "uuid-string"
}
```

## `GET /generate/{job_id}/status`
Polls the status of the generation job.

**Response (200 OK)**
```json
{
  "status": "processing" // or "done", "failed"
}
```
*Note: The frontend should poll this endpoint until `status` is `"done"`.*

## `GET /generate/{job_id}/result`
Retrieves the final generated image and the detected product hotspots.

**Response (200 OK)**
```json
{
  "generated_image_url": "https://s3-bucket-url.com/path/to/generated_image.png",
  "hotspots": [
    {
      "x_percent": 45.5,
      "y_percent": 60.2,
      "product_id": "prod-uuid",
      "product_name": "Minimalist Desk Lamp",
      "product_image_url": "https://s3-bucket-url.com/path/to/lamp.png",
      "buy_link": "https://amazon.com/dp/...",
      "confidence_score": 0.89
    }
  ]
}
```
