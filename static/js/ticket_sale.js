(function () {
    const form = document.getElementById('ticket-sale-form');
    if (!form) return;

    const price = parseFloat(form.dataset.price || '0');
    const bar = document.getElementById('ticket-sale-bar');
    const barSeats = document.getElementById('bar-seats');
    const submitBtn = document.getElementById('bar-submit');
    const selected = new Map();

    function updateBar() {
        barSeats.innerHTML = '';
        let total = 0;
        selected.forEach((data, id) => {
            total += price;
            const chip = document.createElement('div');
            chip.className = 'ticket-chip';
            chip.innerHTML =
                `<span>ряд ${data.row}, место ${data.seat} / ${price} ₽</span>` +
                `<button type="button" data-id="${id}" aria-label="Убрать">×</button>`;
            barSeats.appendChild(chip);
        });

        document.querySelectorAll('input.seat-hidden').forEach((el) => el.remove());

        selected.forEach((_, id) => {
            const input = document.createElement('input');
            input.type = 'hidden';
            input.name = 'hall_seat';
            input.value = id;
            input.className = 'seat-hidden';
            form.appendChild(input);
        });

        if (selected.size > 0) {
            bar.classList.add('visible');
            document.body.classList.add('has-ticket-bar');
            submitBtn.disabled = false;
            submitBtn.textContent = `Продать: ${total} ₽`;
        } else {
            bar.classList.remove('visible');
            document.body.classList.remove('has-ticket-bar');
            submitBtn.disabled = true;
            submitBtn.textContent = 'Выберите места';
        }
    }

    document.querySelectorAll('.seat-dot.available').forEach((btn) => {
        btn.addEventListener('click', () => {
            const id = btn.dataset.id;
            const row = btn.dataset.row;
            const seat = btn.dataset.seat;
            if (selected.has(id)) {
                selected.delete(id);
                btn.classList.remove('selected');
            } else {
                selected.set(id, { row, seat });
                btn.classList.add('selected');
            }
            updateBar();
        });
    });

    barSeats.addEventListener('click', (e) => {
        const btn = e.target.closest('button[data-id]');
        if (!btn) return;
        const id = btn.dataset.id;
        selected.delete(id);
        const dot = document.querySelector(`.seat-dot[data-id="${id}"]`);
        if (dot) dot.classList.remove('selected');
        updateBar();
    });

    submitBtn.disabled = true;
})();
