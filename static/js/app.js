
"use strict";

document.addEventListener("DOMContentLoaded", () => {
    const flashMessages = document.querySelectorAll(".flash");

    flashMessages.forEach((message) => {
        message.setAttribute("role", "status");
    });
});
