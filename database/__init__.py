"""Paquete de base de datos para Calculadora de Energía."""

from database.database import DatabaseError, DatabaseManager

__all__ = ["DatabaseManager", "DatabaseError"]
