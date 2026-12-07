package pe.ated.padron.domain;

import java.math.BigDecimal;

/**
 * Lo que MINAGRI sabe de una persona como productor agrario.
 *
 * @param cultivo en minúsculas (como lo pide notificaciones)
 * @param departamento región de la parcela, en mayúsculas
 * @param hectareas superficie; {@code null} si el dato no vino o es inválido
 * @param celular nueve dígitos; {@code null} si no vino
 * @param correo {@code null} si no vino o no es una dirección válida
 */
public record DatosProductor(
    String cultivo, String departamento, BigDecimal hectareas, String celular, String correo) {}
