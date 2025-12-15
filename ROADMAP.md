# CQFOracle Roadmap

> Planned features and milestones for the CQFOracle Quantitative Finance Platform

---

## Milestones

### v0.1.0 - Core Platform (Current)
**Target: Q4 2025**

- [x] Portfolio CRUD operations
- [x] Asset management
- [x] Holdings management with weight editing
- [x] Yahoo Finance market data integration
- [x] MPT portfolio optimization
- [x] Efficient frontier calculation
- [x] Correlation matrix analysis
- [x] Risk-free rate fetching (US/Thai)
- [x] Dark mode UI
- [x] Responsive design

### v0.2.0 - Risk Analytics
**Target: Q1 2026**

- [ ] Value at Risk (VaR) calculation
  - Historical simulation
  - Parametric method
  - Monte Carlo method
- [ ] Conditional VaR (CVaR / Expected Shortfall)
- [ ] Component VaR
- [ ] Marginal VaR
- [ ] Stress testing scenarios
  - Market crash scenarios
  - Interest rate shocks
  - Currency shocks
- [ ] Drawdown analysis
- [ ] Risk contribution charts

### v0.3.0 - Options Pricing
**Target: Q1 2026**

- [ ] Black-Scholes model
- [ ] Binomial tree model
- [ ] Greeks calculation (Delta, Gamma, Theta, Vega, Rho)
- [ ] Implied volatility calculation
- [ ] Options chain visualization
- [ ] P&L diagrams
- [ ] Strategy builder

### v0.4.0 - Fixed Income
**Target: Q2 2026**

- [ ] Bond valuation
- [ ] Yield to Maturity (YTM)
- [ ] Duration (Macaulay, Modified)
- [ ] Convexity
- [ ] Yield curve construction
- [ ] Bond portfolio analytics

### v0.5.0 - Monte Carlo Simulation
**Target: Q2 2026**

- [ ] Price path simulation
- [ ] Portfolio value simulation
- [ ] Geometric Brownian Motion
- [ ] Correlated asset simulation
- [ ] Fan chart visualization
- [ ] Probability distributions

### v0.6.0 - Factor Models
**Target: Q3 2026**

- [ ] CAPM analysis
- [ ] Fama-French 3-factor model
- [ ] Fama-French 5-factor model
- [ ] Factor exposure analysis
- [ ] Alpha/Beta decomposition
- [ ] Risk attribution

### v0.7.0 - Time Series
**Target: Q3 2026**

- [ ] ARIMA modeling
- [ ] GARCH volatility models
- [ ] Price forecasting
- [ ] Volatility forecasting
- [ ] Model diagnostics

### v1.0.0 - Production Ready
**Target: Q4 2026**

- [ ] User authentication
- [ ] Multi-user support
- [ ] API rate limiting
- [ ] Comprehensive documentation
- [ ] Performance optimization
- [ ] Docker deployment

---

## Feature Requests (Planned Issues)

### High Priority

1. **[Feature] VaR Dashboard**
   - Module: Risk Management
   - Display daily VaR at 95% and 99% confidence
   - Show historical VaR vs actual returns
   - Component breakdown

2. **[Feature] Options Calculator**
   - Module: Options Pricing
   - Black-Scholes calculator
   - Greeks visualization
   - Payoff diagrams

3. **[Feature] Monte Carlo Simulation**
   - Module: Monte Carlo
   - Configurable simulations
   - Fan chart display
   - Probability analysis

### Medium Priority

4. **[Feature] Portfolio Comparison**
   - Module: Portfolio Management
   - Compare multiple portfolios
   - Side-by-side metrics
   - Performance attribution

5. **[Feature] Rebalancing Alerts**
   - Module: Portfolio Management
   - Drift monitoring
   - Rebalancing suggestions
   - Transaction cost analysis

6. **[Feature] Export Reports**
   - Module: UI/UX
   - PDF export
   - Excel export
   - Scheduled reports

### Nice to Have

7. **[Feature] Mobile App**
   - React Native version
   - Push notifications
   - Basic portfolio view

8. **[Feature] Real-time Prices**
   - WebSocket integration
   - Live price updates
   - Alert system

9. **[Feature] Backtesting Engine**
   - Historical strategy testing
   - Performance metrics
   - Transaction simulation

---

## Technical Improvements

- [ ] Add comprehensive test suite
- [ ] Implement caching layer (Redis)
- [ ] Add API documentation (OpenAPI/Swagger)
- [ ] Set up monitoring (Prometheus/Grafana)
- [ ] Implement logging system
- [ ] Add database migrations (Alembic)
- [ ] Create Docker Compose setup
- [ ] Add CI/CD pipeline enhancements

---

## Contributing

Want to contribute? Check out our [GitHub Issues](https://github.com/angelasoulcompanion/CQFOracle/issues) for open tasks!

---

*Last updated: December 2025*
