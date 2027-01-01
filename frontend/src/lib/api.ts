export const API_BASE_URL =
  (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, "") ||
  "http://localhost:8000";

export interface Product {
  id: string;
  name: string;
  category: string;
  image_url: string;
  price: number;
  buy_link: string;
  style_tags?: string | null;
}

export interface SimilarProduct {
  product_id: string;
  name: string;
  category: string;
  price: number;
  image_url: string;
  buy_link: string;
  confidence_score: number;
}

export interface Hotspot {
  x_percent: number;
  y_percent: number;
  product_id: string;
  product_name: string;
  product_image_url: string;
  price: number;
  category: string;
  buy_link: string;
  confidence_score: number;
  similar_products: SimilarProduct[];
}

export interface JobStatusResponse {
  status: "processing" | "done" | "failed";
  generated_image_url?: string | null;
}

export interface JobResultResponse {
  generated_image_url: string;
  hotspots: Hotspot[];
}

export function formatINR(price: number): string {
  if (!price || price <= 0) {
    return "View price";
  }
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(price);
}

export async function createGenerationJob(
  roomImage: File,
  styleReferenceImage: File
): Promise<{ job_id: string }> {
  const formData = new FormData();
  formData.append("room_image", roomImage);
  formData.append("style_reference_image", styleReferenceImage);

  const res = await fetch(`${API_BASE_URL}/generate`, {
    method: "POST",
    body: formData,
  });

  if (!res.ok) {
    const detail = await res.text();
    throw new Error(`Upload failed (${res.status}): ${detail}`);
  }
  return res.json();
}

export async function fetchJobStatus(jobId: string): Promise<JobStatusResponse> {
  const res = await fetch(`${API_BASE_URL}/generate/${jobId}/status`);
  if (!res.ok) {
    throw new Error(`Status check failed (${res.status})`);
  }
  return res.json();
}

export async function fetchJobResult(jobId: string): Promise<JobResultResponse> {
  const res = await fetch(`${API_BASE_URL}/generate/${jobId}/result`);
  if (!res.ok) {
    const detail = await res.text();
    throw new Error(`Could not load result (${res.status}): ${detail}`);
  }
  return res.json();
}

export async function fetchCategories(): Promise<string[]> {
  const res = await fetch(`${API_BASE_URL}/products/categories`);
  if (!res.ok) {
    throw new Error(`Failed to fetch categories (${res.status})`);
  }
  return res.json();
}

export async function fetchProducts(params?: {
  category?: string | null;
  limit?: number;
  offset?: number;
}): Promise<Product[]> {
  const url = new URL(`${API_BASE_URL}/products`);
  if (params?.category) {
    url.searchParams.set("category", params.category);
  }
  url.searchParams.set("limit", String(params?.limit ?? 400));
  if (params?.offset) {
    url.searchParams.set("offset", String(params.offset));
  }

  const res = await fetch(url.toString());
  if (!res.ok) {
    throw new Error(`Failed to fetch products (${res.status})`);
  }
  return res.json();
}
