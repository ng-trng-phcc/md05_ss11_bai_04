import React from 'react';

const PRODUCTS = [
  { id: 'SKU-1001', name: 'Rikkei DevOps Mug', category: 'electronics', price: '$12.00' },
  { id: 'SKU-1002', name: 'Nginx Reverse Proxy Sticker Pack', category: 'accessories', price: '$5.00' },
  { id: 'SKU-1003', name: 'Loopback Cable (1 m)', category: 'electronics', price: '$9.50' },
];

export default function App() {
  const { pathname, search } = window.location;
  const params = new URLSearchParams(search);
  const category = params.get('category');
  const page = params.get('page');
  const visible = category ? PRODUCTS.filter((p) => p.category === category) : PRODUCTS;

  const isAbout = pathname === '/about';
  const isProducts = pathname === '/products';

  return (
    <main className="page" data-frontend-app="rikkei-ss11-bai02-frontend" data-frontend-route={pathname}>
      <header className="hero">
        <span className="badge">FRONTEND UPSTREAM — 127.0.0.1:3000</span>
        <h1>{isAbout ? 'About This Lab' : isProducts ? 'Product Catalog' : 'Rikkei E-Commerce Frontend'}</h1>
        <p className="subtitle">
          React SPA served on internal loopback port 3000 and reached through Nginx port-based path routing.
        </p>
        <nav className="nav">
          <a href="/">Home (/)</a>
          <a href="/about">About (/about)</a>
          <a href="/products">Products (/products)</a>
          <a href="/api/health">API via Nginx (/api/health)</a>
          <a href="/api/request-info">Headers (/api/request-info)</a>
        </nav>
        <div className="meta">
          <span>Route: <code>{pathname}</code></span>
          <span>Query: <code>{search || '(none)'}</code></span>
          <span>Upstream: <code>127.0.0.1:3000</code></span>
          <span>App: <code>rikkei-ss11-bai02-frontend</code></span>
        </div>
      </header>

      {isAbout ? (
        <section className="catalog">
          <h2>Session 11 — Exercise 02: Nginx Path-Based Routing</h2>
          <p>
            Nginx listens on internal port 80, forwards <code>/api/</code> to the API Gateway fixture on{' '}
            <code>127.0.0.1:8080</code>, and forwards all other paths to this React frontend on{' '}
            <code>127.0.0.1:3000</code>. All three services share Nginx's network namespace.
          </p>
          <p>
            This is an educational verification fixture, not a production application: there is no
            database, authentication or checkout.
          </p>
        </section>
      ) : (
        <section className="catalog">
          <h2>Product catalog {category ? `(category: ${category})` : ''}{page ? ` — page ${page}` : ''}</h2>
          <div className="grid">
            {visible.map((product) => (
              <article className="card" key={product.id}>
                <div className="sku">{product.id}</div>
                <h3>{product.name}</h3>
                <p className="category">{product.category}</p>
                <p className="price">{product.price}</p>
              </article>
            ))}
          </div>
          {visible.length === 0 && <p className="empty">No products in this category.</p>}
        </section>
      )}

      <footer className="footer">
        <p>
          Genuine frontend response from <code>rikkei-ss11-bai02-frontend</code>. API calls from this page
          go through the same Nginx endpoint and are routed to the backend upstream.
        </p>
      </footer>
    </main>
  );
}
