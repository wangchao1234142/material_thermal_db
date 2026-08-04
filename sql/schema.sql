CREATE DATABASE IF NOT EXISTS material_thermal_db
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;

USE material_thermal_db;

CREATE TABLE IF NOT EXISTS materials (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(120) NOT NULL,
  grade VARCHAR(120) NULL,
  category VARCHAR(80) NULL,
  supplier VARCHAR(120) NULL,
  note TEXT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_material_name_grade (name, grade)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS thermal_properties (
  id INT AUTO_INCREMENT PRIMARY KEY,
  material_id INT NOT NULL,
  temperature_c DECIMAL(10, 3) NOT NULL,
  density_kg_m3 DECIMAL(12, 4) NULL,
  thermal_conductivity_w_mk DECIMAL(12, 4) NULL,
  specific_heat_j_kgk DECIMAL(12, 4) NULL,
  thermal_diffusivity_m2_s DECIMAL(14, 8) NULL,
  linear_expansion_1_k DECIMAL(14, 8) NULL,
  source VARCHAR(255) NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_thermal_material
    FOREIGN KEY (material_id) REFERENCES materials(id)
    ON DELETE CASCADE,
  UNIQUE KEY uq_material_temperature (material_id, temperature_c)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
