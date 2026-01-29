document.addEventListener("DOMContentLoaded", () => {
    const timerEl = document.getElementById("timer");
    const form = document.getElementById("quiz-form");
    if (!timerEl || !form) return;

    let seconds = parseInt(timerEl.getAttribute("data-seconds") || "0", 10);

    function render() {
        const m = Math.floor(seconds / 60);
        const s = seconds % 60;
        timerEl.textContent = `${m.toString().padStart(2, "0")}:${s.toString().padStart(2, "0")}`;
    }

    function tick() {
        if (seconds <= 0) {
            render();
            form.submit();
            return;
        }
        seconds -= 1;
        render();
        setTimeout(tick, 1000);
    }

    render();
    setTimeout(tick, 1000);
});

