-- 1. Tabla de Departamentos
CREATE TABLE IF NOT EXISTS departamentos (
    id_departamento INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE
);

-- 2. Tabla de Ciudades (Evita asignaciones erróneas)
CREATE TABLE IF NOT EXISTS ciudades (
    id_ciudad INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    id_departamento INTEGER,
    FOREIGN KEY (id_departamento) REFERENCES departamentos(id_departamento)
);

-- 3. Tabla de Escolaridad (Para que sea dinámico desde la app)
CREATE TABLE IF NOT EXISTS niveles_escolaridad (
    id_escolaridad INTEGER PRIMARY KEY AUTOINCREMENT,
    descripcion TEXT NOT NULL UNIQUE
);

-- 4. Tabla de Usuarios (Encuestadores y Supervisores)
CREATE TABLE IF NOT EXISTS usuarios (
    id_usuario INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    rol TEXT CHECK(rol IN ('Encuestador', 'Supervisor')) NOT NULL
);

-- 5. Tabla de Encuestados (Sin cédula ni datos sensibles)
CREATE TABLE IF NOT EXISTS encuestados (
    id_encuestado INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    fecha_nacimiento DATE NOT NULL,
    id_ciudad_nacimiento INTEGER,
    id_ciudad_residencia INTEGER,
    id_escolaridad INTEGER,
    FOREIGN KEY (id_ciudad_nacimiento) REFERENCES ciudades(id_ciudad),
    FOREIGN KEY (id_ciudad_residencia) REFERENCES ciudades(id_ciudad),
    FOREIGN KEY (id_escolaridad) REFERENCES niveles_escolaridad(id_escolaridad)
);

-- 6. Tabla de Encuestas (Trazabilidad y validación estricta usando AM/PM)
CREATE TABLE IF NOT EXISTS encuestas (
    id_encuesta INTEGER PRIMARY KEY AUTOINCREMENT,
    id_encuestado INTEGER,
    id_encuestador INTEGER,
    fecha_captura DATE NOT NULL,
    jornada TEXT CHECK(jornada IN ('AM', 'PM')) NOT NULL,
    FOREIGN KEY (id_encuestado) REFERENCES encuestados(id_encuestado),
    FOREIGN KEY (id_encuestador) REFERENCES usuarios(id_usuario)
);