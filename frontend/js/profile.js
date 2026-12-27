
document.addEventListener("DOMContentLoaded", async () => {
    const profileForm = document.getElementById("profileForm");
    const profileMessage = document.getElementById("profileMessage");
    const resumeMessage = document.getElementById("resumeMessage");

    function showMessage(element, message, isError = false) {
        if (!element) return;

        element.textContent = message;
        element.style.color = isError ? "#c0392b" : "#16803c";
    }

    // Load candidate profile
    try {
        const user = await api.get("/api/v1/users/me");

        document.getElementById("full_name").value = user.full_name || "";
        document.getElementById("email").value = user.email || "";
        document.getElementById("phone").value =
            user.phone_number || user.phone || "";

        document.getElementById("skills").value =
            Array.isArray(user.skills)
                ? user.skills.join(", ")
                : (user.skills || "");

    } catch (error) {
        showMessage(
            profileMessage,
            error.message || "Could not load profile.",
            true
        );
    }

    // Update candidate profile
    if (profileForm) {
        profileForm.addEventListener("submit", async (event) => {
            event.preventDefault();

            const skills = document.getElementById("skills").value
                .split(",")
                .map(skill => skill.trim())
                .filter(Boolean);

            const profileData = {
                full_name: document.getElementById("full_name").value.trim(),
                phone: document.getElementById("phone").value.trim(),
                skills: skills
            };

            try {
                await api.put("/api/v1/users/me", profileData);

                showMessage(
                    profileMessage,
                    "Profile updated successfully."
                );

            } catch (error) {
                showMessage(
                    profileMessage,
                    error.message || "Profile update failed.",
                    true
                );
            }
        });
    }

    // View uploaded resume
    const viewResumeBtn = document.getElementById("viewResumeBtn");

    if (viewResumeBtn) {
        viewResumeBtn.addEventListener("click", async () => {
            try {
                const data = await api.get("/api/v1/users/resume");
                const resumeUrl =
                    data.signed_url || data.resume_url || data.url;

                if (resumeUrl) {
                    window.open(
                        resumeUrl,
                        "_blank",
                        "noopener,noreferrer"
                    );

                    showMessage(resumeMessage, "Resume link opened.");
                } else {
                    showMessage(
                        resumeMessage,
                        "No resume link was returned.",
                        true
                    );
                }

            } catch (error) {
                showMessage(
                    resumeMessage,
                    error.message || "Could not retrieve resume.",
                    true
                );
            }
        });
    }

    // Logout
    const logoutBtn = document.getElementById("logoutBtn");

    if (logoutBtn) {
        logoutBtn.addEventListener("click", () => {
            api.logout();
        });
    }
});
