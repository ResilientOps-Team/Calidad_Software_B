package pe.ated.padron.domain;

import java.time.Instant;

/** Una persona tal como está guardada, con la fecha en que entró al padrón. */
public record CiudadanoGuardado(Ciudadano ciudadano, Instant creadoEn) {}
