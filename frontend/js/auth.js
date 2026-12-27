
/* ==========================================
   JobConnectAI 1.0.0
   Authentication System
   File: frontend/js/auth.js
========================================== */

document.addEventListener("DOMContentLoaded", function () {

    const loginForm = document.getElementById("loginForm");

    const registerForm = document.getElementById("registerForm");

    const recruiterRegisterForm = document.getElementById(
        "recruiterRegisterForm"
    );

    // ======================================
    // DISPLAY SUCCESS AND ERROR MESSAGES
    // ======================================

    function showMessage(form, message, type = "error") {

        let messageBox = document.getElementById("authMessage");

        if (!messageBox) {

            messageBox = document.createElement("div");

            messageBox.id = "authMessage";
            messageBox.className = "auth-message";

            const target = form || loginForm;

            if (target) {
                target.parentNode.insertBefore(
                    messageBox,
                    target
                );
            }
        }

        if (messageBox) {

            messageBox.textContent = message;

            messageBox.className =
                `auth-message ${type}`;
        }
    }

    // ======================================
    // BUTTON LOADING STATE
    // ======================================

    function setLoading(form, loading, originalText) {

        const button = form.querySelector(
            'button[type="submit"]'
        );

        if (!button) return;

        button.disabled = loading;

        button.textContent = loading
            ? "Please wait..."
            : originalText;
    }

    // ======================================
    // GET FORM VALUES
    // ======================================

    function getValue(form, name) {

        return form.elements[name]?.value.trim() || "";
    }

    // ======================================
    // CANDIDATE AND RECRUITER LOGIN
    // ======================================

    if (loginForm) {

        loginForm.addEventListener(
            "submit",
            async function (event) {

                event.preventDefault();

                const email = getValue(loginForm, "email");

                const password =
                    loginForm.elements.password.value;

                const role =
                    loginForm.dataset.role || "candidate";

                const endpoint =
                    role === "recruiter"
                        ? "/api/v1/auth/login/recruiter"
                        : "/api/v1/auth/login";

                const button = loginForm.querySelector(
                    'button[type="submit"]'
                );

                const originalText = button.textContent;

                try {

                    setLoading(
                        loginForm,
                        true,
                        originalText
                    );

                    const data = await api.post(
                        endpoint,
                        {
                            email: email,
                            password: password
                        }
                    );

                    // Store authentication session
                    api.setSession(data);

                    showMessage(
                        loginForm,
                        "Login successful! Redirecting...",
                        "success"
                    );

                    // Redirect according to account type
                    if (role === "recruiter") {

                        window.location.href =
                            "recruiter/dashboard.html";

                    } else {

                        window.location.href =
                            "profile.html";
                    }

                } catch (error) {

                    showMessage(
                        loginForm,
                        error.message,
                        "error"
                    );

                    setLoading(
                        loginForm,
                        false,
                        originalText
                    );
                }
            }
        );
    }

    // ======================================
    // CANDIDATE REGISTRATION
    // ======================================

    if (registerForm) {

        registerForm.addEventListener(
            "submit",
            async function (event) {

                event.preventDefault();

                const button = registerForm.querySelector(
                    'button[type="submit"]'
                );

                const originalText = button.textContent;

                const password =
                    registerForm.elements.password.value;

                const confirmPassword =
                    registerForm.elements.candidateConfirmPassword?.value ||
                    document.getElementById(
                        "candidateConfirmPassword"
                    )?.value ||
                    "";

                // Check password confirmation
                if (password !== confirmPassword) {

                    showMessage(
                        registerForm,
                        "Passwords do not match.",
                        "error"
                    );

                    return;
                }

                const payload = {

                    full_name: getValue(
                        registerForm,
                        "full_name"
                    ),

                    email: getValue(
                        registerForm,
                        "email"
                    ),

                    phone_number: getValue(
                        registerForm,
                        "phone_number"
                    ),

                    password: password
                };

                try {

                    setLoading(
                        registerForm,
                        true,
                        originalText
                    );

                    // Send registration request
                    await api.post(
                        "/api/v1/auth/register",
                        payload
                    );

                    // Clear form information
                    registerForm.reset();

                    registerForm.hidden = true;

                    showMessage(
                        registerForm,
                        "Candidate registered successfully! Redirecting to login...",
                        "success"
                    );

                    // Redirect to login page
                    setTimeout(function () {

                        window.location.href =
                            "login.html";

                    }, 1500);

                } catch (error) {

                    showMessage(
                        registerForm,
                        error.message,
                        "error"
                    );

                    setLoading(
                        registerForm,
                        false,
                        originalText
                    );
                }
            }
        );
    }

    // ======================================
    // RECRUITER REGISTRATION
    // ======================================

    if (recruiterRegisterForm) {

        recruiterRegisterForm.addEventListener(
            "submit",
            async function (event) {

                event.preventDefault();

                const button =
                    recruiterRegisterForm.querySelector(
                        'button[type="submit"]'
                    );

                const originalText = button.textContent;

                const password =
                    recruiterRegisterForm.elements.password.value;

                const confirmPassword =
                    document.getElementById(
                        "recruiterConfirmPassword"
                    )?.value || "";

                // Check password confirmation
                if (password !== confirmPassword) {

                    showMessage(
                        recruiterRegisterForm,
                        "Passwords do not match.",
                        "error"
                    );

                    return;
                }

                const payload = {

                    company_name: getValue(
                        recruiterRegisterForm,
                        "company_name"
                    ),

                    email: getValue(
                        recruiterRegisterForm,
                        "email"
                    ),

                    phone_number: getValue(
                        recruiterRegisterForm,
                        "phone_number"
                    ),

                    password: password
                };

                try {

                    setLoading(
                        recruiterRegisterForm,
                        true,
                        originalText
                    );

                    // Send recruiter registration request
                    await api.post(
                        "/api/v1/auth/register/recruiter",
                        payload
                    );

                    // Clear form information
                    recruiterRegisterForm.reset();

                    recruiterRegisterForm.hidden = true;

                    showMessage(
                        recruiterRegisterForm,
                        "Recruiter registered successfully! Redirecting to login...",
                        "success"
                    );

                    // Redirect to login page
                    setTimeout(function () {

                        window.location.href =
                            "login.html";

                    }, 1500);

                } catch (error) {

                    showMessage(
                        recruiterRegisterForm,
                        error.message,
                        "error"
                    );

                    setLoading(
                        recruiterRegisterForm,
                        false,
                        originalText
                    );
                }
            }
        );
    }

});
