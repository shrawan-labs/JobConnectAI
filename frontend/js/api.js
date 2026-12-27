
/* ==========================================
   JobConnectAI 1.0.0
   API Configuration and Communication
   File: frontend/js/api.js
========================================== */

const API_BASE_URL =
    window.location.hostname === "localhost" ||
    window.location.hostname === "127.0.0.1"
        ? "https://jobconnectai-seven.vercel.app"
        : "";

const api = {

    // Get stored access token
    getToken() {
        return localStorage.getItem("access_token");
    },

    // Save login session
    setSession(data) {

        if (data.access_token) {
            localStorage.setItem(
                "access_token",
                data.access_token
            );
        }

        if (data.refresh_token) {
            localStorage.setItem(
                "refresh_token",
                data.refresh_token
            );
        }

        if (data.user?.role) {
            localStorage.setItem(
                "role",
                data.user.role
            );
        }

        if (data.user) {
            localStorage.setItem(
                "user",
                JSON.stringify(data.user)
            );
        }
    },

    // Clear stored session
    clearSession() {
        localStorage.removeItem("access_token");
        localStorage.removeItem("refresh_token");
        localStorage.removeItem("role");
        localStorage.removeItem("user");
    },

    // Main API request function
    async request(endpoint, options = {}) {

        const headers = {
            ...(options.headers || {})
        };

        const token = this.getToken();

        if (token) {
            headers.Authorization = `Bearer ${token}`;
        }

        const isFormData =
            options.body instanceof FormData;

        if (options.body && !isFormData) {
            headers["Content-Type"] = "application/json";
        }

        // Normalize jobs endpoint to prevent
        // FastAPI trailing-slash redirects
        const normalizedEndpoint = endpoint.replace(
            /^\/api\/v1\/jobs(?=\?|$)/,
            "/api/v1/jobs/"
        );

        const response = await fetch(
            `${API_BASE_URL}${normalizedEndpoint}`,
            {
                ...options,
                headers
            }
        );

        const contentType =
            response.headers.get("content-type") || "";

        const data = contentType.includes("application/json")
            ? await response.json()
            : await response.text();

        if (!response.ok) {

            const message =
                typeof data === "object"
                    ? data.detail ||
                      data.message ||
                      "Something went wrong."
                    : data || "Something went wrong.";

            throw new Error(message);
        }

        return data;
    },

    // GET request
    get(endpoint) {
        return this.request(endpoint);
    },

    // POST request
    post(endpoint, body) {
        return this.request(endpoint, {
            method: "POST",
            body: body instanceof FormData
                ? body
                : JSON.stringify(body)
        });
    },

    // PUT request
    put(endpoint, body) {
        return this.request(endpoint, {
            method: "PUT",
            body: JSON.stringify(body)
        });
    },

    // PATCH request
    patch(endpoint, body = {}) {
        return this.request(endpoint, {
            method: "PATCH",
            body: JSON.stringify(body)
        });
    },

    // DELETE request
    delete(endpoint) {
        return this.request(endpoint, {
            method: "DELETE"
        });
    },

    // Logout user
    logout() {
        this.clearSession();
        window.location.href = "/login.html";
    }
};

// Make API available to all frontend JavaScript files
window.api = api;
