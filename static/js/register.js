document.addEventListener('DOMContentLoaded', function () {
    const form = document.querySelector('form');
    if (!form) return;
    const submitBtn = form.querySelector('button[type="submit"]');

    // 1. Show / Hide button randu password box-ilum
    ['password1', 'password2'].forEach(function (name) {
        const input = document.querySelector('input[name="' + name + '"]');
        if (!input) return;

        const wrapper = document.createElement('div');
        wrapper.style.position = 'relative';
        input.parentNode.insertBefore(wrapper, input);
        wrapper.appendChild(input);

        const toggle = document.createElement('button');
        toggle.type = 'button';
        toggle.textContent = 'Show';
        toggle.setAttribute('aria-label', 'Show password');
        toggle.style.cssText =
            'position:absolute;right:10px;top:50%;transform:translateY(-50%);' +
            'background:none;border:none;color:#a8832f;font-size:13px;' +
            'font-weight:600;cursor:pointer;padding:4px 8px;';
        wrapper.appendChild(toggle);
        input.style.paddingRight = '70px';

        toggle.addEventListener('click', function () {
            const show = input.type === 'password';
            input.type = show ? 'text' : 'password';
            toggle.textContent = show ? 'Hide' : 'Show';
            toggle.setAttribute('aria-label', show ? 'Hide password' : 'Show password');
        });
    });

    // 2. Password match live check
    const p1 = document.querySelector('input[name="password1"]');
    const p2 = document.querySelector('input[name="password2"]');
    if (p1 && p2) {
        const msg = document.createElement('small');
        msg.style.cssText = 'display:block;margin-top:4px;font-size:13px;';
        p2.closest('.mb-3').appendChild(msg);

        function check() {
            if (!p2.value) { msg.textContent = ''; return; }
            const ok = p1.value === p2.value;
            msg.textContent = ok ? 'Passwords match' : 'Passwords do not match';
            msg.style.color = ok ? '#2e7d32' : '#b02a37';
        }
        p1.addEventListener('input', check);
        p2.addEventListener('input', check);
    }

    // 3. Caps Lock warning (password1)
    if (p1) {
        const caps = document.createElement('small');
        caps.textContent = 'Caps Lock is ON';
        caps.style.cssText = 'color:#b02a37;display:none;margin-top:4px;';
        p1.closest('.mb-3').appendChild(caps);
        p1.addEventListener('keyup', function (e) {
            caps.style.display = e.getModifierState('CapsLock') ? 'block' : 'none';
        });
        p1.addEventListener('blur', function () { caps.style.display = 'none'; });
    }

    // 4. Double submit thadayuka
    form.addEventListener('submit', function () {
        if (submitBtn) {
            submitBtn.disabled = true;
            submitBtn.textContent = 'Creating account...';
        }
    });

    // 5. Back button-il button veendum ready aakkuka
    window.addEventListener('pageshow', function (e) {
        if (e.persisted && submitBtn) {
            submitBtn.disabled = false;
            submitBtn.textContent = 'Register';
        }
    });

    // 6. Phone-il focus aaya field screen-inte nadu-vil kondu varuka
    form.querySelectorAll('input').forEach(function (input) {
        input.addEventListener('focus', function () {
            if (window.matchMedia('(max-width: 768px)').matches) {
                setTimeout(function () {
                    input.scrollIntoView({ behavior: 'smooth', block: 'center' });
                }, 300);
            }
        });
    });
});