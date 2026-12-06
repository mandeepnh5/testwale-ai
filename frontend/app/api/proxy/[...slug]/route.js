/**
 * @file proxy/route.js
 * @description Utility for forwarding requests from Next.js to a backend server with timeout and payload size limits.
 *
 * Exports:
 *   - fetchWithTimeout: Utility function to perform fetch requests with a timeout.
 *
 * Constants:
 *   - BACKEND_BASE_URL: The base URL of the backend server to which requests will be proxied.
 *   - TIMEOUT_MS: Default timeout for requests (5 minutes).
 *   - MAX_PAYLOAD_BYTES: Maximum payload size (100 MB).
 */
const BACKEND_BASE_URL = "http://localhost:8000";
const TIMEOUT_MS = 5 * 60 * 1000; // 5 minutes
const MAX_PAYLOAD_BYTES = 100 * 1024 * 1024; // 100 MB

/**
 * Performs a fetch request with a timeout.
 * @param {RequestInfo} resource - The resource to fetch.
 * @param {Object} [options={}] - Fetch options.
 * @param {number} [options.timeout=TIMEOUT_MS] - Timeout in milliseconds.
 * @returns {Promise<Response>} - The fetch response.
 * @throws {AbortError} - If the request times out.
 */

async function fetchWithTimeout(resource, options = {}) {
    const { timeout = TIMEOUT_MS } = options;
    const controller = new AbortController();
    const id = setTimeout(() => controller.abort(), timeout);
    try {
        const response = await fetch(resource, {
            ...options,
            signal: controller.signal,
        });
        return response;
    } finally {
        clearTimeout(id);
    }
}

export const runtime = "nodejs";

/**
 * Proxy POST requests to the backend, enforcing payload size and request timeout.
 * Accepts dynamic slug for flexible backend API routing.
 * Forwards all headers except 'host'.
 *
 * @param {Request} request - The incoming Next.js request object.
 * @param {object} context - The route context, including dynamic params.
 * @returns {Promise<Response>} - The proxied backend response, or an error response.
 */

export async function POST(request, context) {
    const { params } = context;
    const awaitedParams = await params;
    // Enforce payload size limit
    const contentLength = request.headers.get("content-length");
    if (contentLength && parseInt(contentLength, 10) > MAX_PAYLOAD_BYTES) {
        return new Response("Payload too large", { status: 413 });
    }

    const slug = awaitedParams.slug ? awaitedParams.slug.join("/") : "";
    const backendUrl = `${BACKEND_BASE_URL}/${slug}`;
    let body = undefined;
    if (request.body) {
        body = Buffer.from(await request.arrayBuffer());
    }
    // Remove host header
    const headers = { ...Object.fromEntries(request.headers) };
    delete headers.host;
    try {
        const backendResponse = await fetchWithTimeout(backendUrl, {
            method: "POST",
            headers,
            body,
            timeout: TIMEOUT_MS,
        });

        return new Response(backendResponse.body, {
            status: backendResponse.status,
            headers: backendResponse.headers,
        });
    } catch (error) {
        console.error("Proxy error:", error);
        if (error.name === "AbortError") {
            return new Response("Request timed out", { status: 504 });
        }
        return new Response("Proxy error", { status: 500 });
    }
}

/**
 * Proxy GET requests to the backend, preserving query parameters and headers.
 * Accepts dynamic slug for flexible backend API routing.
 * Forwards all headers except 'host'.
 *
 * @param {Request} request - The incoming Next.js request object.
 * @param {object} context - The route context, including dynamic params.
 * @returns {Promise<Response>} - The proxied backend response, or an error response.
 */
export async function GET(request, context) {
    const { params } = context;
    const awaitedParams = await params;
    const slug = awaitedParams.slug ? awaitedParams.slug.join("/") : "";
    const backendUrl = `${BACKEND_BASE_URL}/${slug}${request.nextUrl.search || ""}`;
    // Remove host header
    const headers = { ...Object.fromEntries(request.headers) };
    delete headers.host;
    try {
        const backendResponse = await fetchWithTimeout(backendUrl, {
            method: "GET",
            headers,
            timeout: TIMEOUT_MS,
        });

        return new Response(backendResponse.body, {
            status: backendResponse.status,
            headers: backendResponse.headers,
        });
    } catch (error) {
        console.error("Proxy error:", error);
        if (error.name === "AbortError") {
            return new Response("Request timed out", { status: 504 });
        }
        return new Response("Proxy error", { status: 500 });
    }
}