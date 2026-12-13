`timescale 1ns / 1ps

module adxl362_driver (
    input wire clk,

    output reg spi_start = 0,
    output reg [63:0] spi_tx = 0,
    output reg [6:0] spi_length = 24,

    input wire [63:0] spi_rx,
    input wire spi_busy,
    input wire spi_done,

    output reg signed [11:0] x_data = 0,
    output reg signed [11:0] y_data = 0,
    output reg signed [11:0] z_data = 0,

    output reg data_valid = 0,
    output reg sensor_ok = 0
);

    reg [3:0] state = 0;
    reg [31:0] delay_count = 0;

    always @(posedge clk) begin

        spi_start <= 0;
        data_valid <= 0;

        case (state)

            // Initial power-up delay

            0: begin

                if (delay_count == 9999999) begin
                    delay_count <= 0;
                    state <= 1;
                end else
                    delay_count <= delay_count + 1;

            end

            // Software reset

            1: begin

                if (!spi_busy) begin

                    spi_tx <= 64'h0A1F520000000000;
                    spi_length <= 24;
                    spi_start <= 1;

                    state <= 2;

                end
            end

            2: begin
                if (spi_done)
                    state <= 3;
            end

            // Wait after reset

            3: begin

                if (delay_count == 999999) begin
                    delay_count <= 0;
                    state <= 4;
                end else
                    delay_count <= delay_count + 1;

            end

            // Read device ID

            4: begin

                if (!spi_busy) begin

                    spi_tx <= 64'h0B00000000000000;
                    spi_length <= 24;
                    spi_start <= 1;

                    state <= 5;

                end
            end

            5: begin

                if (spi_done) begin

                    if (spi_rx[7:0] == 8'hAD) begin

                        sensor_ok <= 1;
                        state <= 6;

                    end else begin

                        sensor_ok <= 0;
                        state <= 0;

                    end
                end
            end

            // Configure +/-2g and 400 Hz ODR
            // HALF_BW = 1

            6: begin

                if (!spi_busy) begin

                    spi_tx <= 64'h0A2C150000000000;
                    spi_length <= 24;
                    spi_start <= 1;

                    state <= 7;

                end
            end

            7: begin
                if (spi_done)
                    state <= 8;
            end

            // Measurement mode

            8: begin

                if (!spi_busy) begin

                    spi_tx <= 64'h0A2D020000000000;
                    spi_length <= 24;
                    spi_start <= 1;

                    state <= 9;

                end
            end

            9: begin
                if (spi_done)
                    state <= 10;
            end

            // Sensor stabilization

            10: begin

                if (delay_count == 9999999) begin

                    delay_count <= 0;
                    state <= 11;

                end else
                    delay_count <= delay_count + 1;

            end

            // Read STATUS register 0x0B

            11: begin

                if (!spi_busy) begin

                    spi_tx <= 64'h0B0B000000000000;
                    spi_length <= 24;
                    spi_start <= 1;

                    state <= 12;

                end
            end

            // Check DATA_READY

            12: begin

                if (spi_done) begin

                    if (spi_rx[0])
                        state <= 13;
                    else
                        state <= 11;

                end
            end

            // Burst read X, Y and Z

            13: begin

                if (!spi_busy) begin

                    spi_tx <= 64'h0B0E000000000000;
                    spi_length <= 64;
                    spi_start <= 1;

                    state <= 14;

                end
            end

            // Extract signed 12-bit measurements

            14: begin

                if (spi_done) begin

                    x_data <= {
                        spi_rx[35:32],
                        spi_rx[47:40]
                    };

                    y_data <= {
                        spi_rx[19:16],
                        spi_rx[31:24]
                    };

                    z_data <= {
                        spi_rx[3:0],
                        spi_rx[15:8]
                    };

                    data_valid <= 1;

                    state <= 11;

                end
            end

            default: state <= 0;

        endcase
    end

endmodule
