/** Logo compacto nas páginas de autenticação (ícone de instalação vem dos PNG em public/). */
export function AuthCardBrand() {
  return (
    <div className="auth-card-brand">
      <img
        src="/logo-lojaparola.svg"
        alt="Bee AutoProfit"
        className="auth-card-brand__logo"
        width={120}
        height={42}
        decoding="async"
      />
    </div>
  );
}
