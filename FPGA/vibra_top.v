`timescale 1ns / 1ps

module vibra_top (
    input wire CLK100MHZ,

    input wire ACL_MISO,
    output wire ACL_MOSI,
    output wire ACL_SCLK,
    output wire ACL_CSN,

    output reg [15:0] LED = 0,

    output wire [6:0] seg,
    output wire [7:0] an,
    output wire dp,

    output wire UART_TX
);

    // =====================================
    // INTERNAL SIGNALS
    // =====================================

    wire spi_start;
    wire spi_busy;
    wire spi_done;

    wire [63:0] spi_tx;
    wire [63:0] spi_rx;
    wire [6:0] spi_length;

    wire signed [11:0] x_data;
    wire signed [11:0] y_data;
    wire signed [11:0] z_data;

    wire data_valid;
    wire sensor_ok;

    wire signed [12:0] x_filtered;
    wire signed [12:0] y_filtered;
    wire signed [12:0] z_filtered;

    wire filter_valid;

    wire [15:0] rms_value;
    wire [15:0] peak_value;

    wire rms_valid;

    reg measurement_ready = 0;

    // =====================================
    // 1. SPI MASTER - 64 BITS
    // =====================================

    spi_master SPI (
        .clk(CLK100MHZ),
        .start(spi_start),
        .tx_data(spi_tx),
        .bit_length(spi_length),
        .miso(ACL_MISO),

        .mosi(ACL_MOSI),
        .sclk(ACL_SCLK),
        .cs_n(ACL_CSN),

        .busy(spi_busy),
        .done(spi_done),
        .rx_data(spi_rx)
    );

    // =====================================
    // 2. ADXL362 DRIVER - BURST READ
    // =====================================

    adxl362_driver SENSOR (
        .clk(CLK100MHZ),

        .spi_start(spi_start),
        .spi_tx(spi_tx),
        .spi_length(spi_length),

        .spi_rx(spi_rx),
        .spi_busy(spi_busy),
        .spi_done(spi_done),

        .x_data(x_data),
        .y_data(y_data),
        .z_data(z_data),

        .data_valid(data_valid),
        .sensor_ok(sensor_ok)
    );

    // =====================================
    // 3. DIGITAL FILTER
    // =====================================

    vibration_filter FILTER (
        .clk(CLK100MHZ),
        .data_valid(data_valid),

        .x_data(x_data),
        .y_data(y_data),
        .z_data(z_data),

        .x_filtered(x_filtered),
        .y_filtered(y_filtered),
        .z_filtered(z_filtered),

        .filter_valid(filter_valid)
    );

    // =====================================
    // 4. RMS AND PEAK CALCULATOR
    // =====================================

    rms_calculator RMS (
        .clk(CLK100MHZ),
        .filter_valid(filter_valid),

        .x_filtered(x_filtered),
        .y_filtered(y_filtered),
        .z_filtered(z_filtered),

        .rms_value(rms_value),
        .peak_value(peak_value),
        .rms_valid(rms_valid)
    );

    // =====================================
    // 5. MEASUREMENT READY
    // =====================================

    always @(posedge CLK100MHZ) begin

        if (!sensor_ok)
            measurement_ready <= 0;

        else if (rms_valid)
            measurement_ready <= 1;

    end

    // =====================================
    // 6. SEVEN-SEGMENT DISPLAY
    // =====================================

    display_7seg DISPLAY (
        .clk(CLK100MHZ),

        .enable(sensor_ok && measurement_ready),

        .rms_value(rms_value),
        .peak_value(peak_value),

        .seg(seg),
        .an(an),
        .dp(dp)
    );

    // =====================================
    // 7. ALARM CONTROLLER
    // =====================================

    localparam [15:0] WARNING_THRESHOLD = 16'd50;
    localparam [15:0] DANGER_THRESHOLD = 16'd150;

    always @(posedge CLK100MHZ) begin

        LED <= 16'b0;

        // Sensor connection

        LED[15] <= sensor_ok;

        if (sensor_ok && measurement_ready) begin

            if (rms_value < WARNING_THRESHOLD) begin

                // NORMAL
                LED[0] <= 1'b1;

            end else if (rms_value < DANGER_THRESHOLD) begin

                // WARNING
                LED[7] <= 1'b1;

            end else begin

                // DANGER
                LED[14] <= 1'b1;

            end
        end
    end

    // =====================================
    // 8. UART DATA STREAMER
    // =====================================

    data_streamer STREAMER (
        .clk(CLK100MHZ),

        .sample_valid(
            filter_valid &&
            sensor_ok &&
            measurement_ready
        ),

        .x_filtered(x_filtered),
        .y_filtered(y_filtered),
        .z_filtered(z_filtered),

        .rms_value(rms_value),
        .peak_value(peak_value),

        .uart_out(UART_TX)
    );

endmodule