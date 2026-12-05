document.addEventListener('DOMContentLoaded', function () {
    const form = document.querySelector('form');
    const username = document.querySelector('input[name="username"]');
    const password = document.querySelector('input[name="password"]');
    if (!form || !username || !password) return;
    const submitBtn = form.querySelector('button[type="submit"]');
    if (!submitBtn) return;

    // 1. Page load-il username box-il automatic focus
    //    (phone-il keyboard thaanayi varaathirikkaan, desktop-il mathram)
    if (window.matchMedia('(hover: hover)').matches) {
        username.focus();
    }

    // 2. Password show / hide button
    const wrapper = document.createElement('div');
    wrapper.style.position = 'relative';
    password.parentNode.insertBefore(wrapper, password);
    wrapper.appendChild(password);

    const toggle = document.createElement('button');
    toggle.type = 'button';
    toggle.textContent = 'Show';
    toggle.setAttribute('aria-label', 'Show password');
    toggle.style.cssText =
        'position:absolute;right:10px;top:50%;transform:translateY(-50%);' +
        'background:none;border:none;color:#a8832f;font-size:13px;' +
        'font-weight:600;cursor:pointer;padding:4px 8px;';
    wrapper.appendChild(toggle);
    password.style.paddingRight = '70px';

    toggle.addEventListener('click', function () {
        const show = password.type === 'password';
        password.type = show ? 'text' : 'password';
        toggle.textContent = show ? 'Hide' : 'Show';
        toggle.setAttribute('aria-label', show ? 'Hide password' : 'Show password');
    });

    // 3. Caps Lock warning
    const caps = document.createElement('small');
    caps.textContent = 'Caps Lock is ON';
    caps.style.cssText = 'color:#b02a37;display:none;margin-top:4px;';
    wrapper.after(caps);

    password.addEventListener('keyup', function (e) {
        caps.style.display = e.getModifierState('CapsLock') ? 'block' : 'none';
    });
    password.addEventListener('blur', function () {
        caps.style.display = 'none';
    });

    // 4. Double submit thadayuka + loading state
    form.addEventListener('submit', function () {
        submitBtn.disabled = true;
        submitBtn.textContent = 'Logging in...';
    });

    // 5. Back button-il varumbol button veendum ready aakkuka
    window.addEventListener('pageshow', function (e) {
        if (e.persisted) {
            submitBtn.disabled = false;
            submitBtn.textContent = 'Login';
        }
    });

    // 6. Phone keyboard open aakumbol focus aaya field scroll cheyyuka
    [username, password].forEach(function (input) {
        input.addEventListener('focus', function () {
            if (window.matchMedia('(max-width: 768px)').matches) {
                setTimeout(function () {
                    input.scrollIntoView({ behavior: 'smooth', block: 'center' });
                }, 300);
            }
        });
    });
});