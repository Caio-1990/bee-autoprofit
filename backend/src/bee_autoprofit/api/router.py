from fastapi import APIRouter

from bee_autoprofit.api.routes import (
    auth,
    commissions,
    dashboard,
    employees,
    finance,
    financial_entries,
    fipe,
    health,
    integrations,
    reports,
    settings,
    simulator,
    superadmin,
    users,
    vehicles,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(integrations.router)
api_router.include_router(auth.router)
api_router.include_router(superadmin.router)
api_router.include_router(users.router)
api_router.include_router(vehicles.router)
api_router.include_router(employees.router)
api_router.include_router(commissions.router)
api_router.include_router(reports.router)
api_router.include_router(dashboard.router)
api_router.include_router(finance.router)
api_router.include_router(financial_entries.router)
api_router.include_router(settings.router)
api_router.include_router(simulator.router)
api_router.include_router(fipe.router)
