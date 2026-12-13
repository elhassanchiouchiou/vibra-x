`timescale 1ns / 1ps

module vibration_filter (
    input wire clk,
    input wire data_valid,

    input wire signed [11:0] x_data,
    input wire signed [11:0] y_data,
    input wire signed [11:0] z_data,

    output reg signed [12:0] x_filtered = 0,
    output reg signed [12:0] y_filtered = 0,
    output reg signed [12:0] z_filtered = 0,

    output reg filter_valid = 0
);

    reg signed [23:0] avg_x = 0;
    reg signed [23:0] avg_y = 0;
    reg signed [23:0] avg_z = 0;

    reg initialized = 0;

    wire signed [23:0] x_fixed;
    wire signed [23:0] y_fixed;
    wire signed [23:0] z_fixed;

    assign x_fixed = {{4{x_data[11]}}, x_data, 8'b0};
    assign y_fixed = {{4{y_data[11]}}, y_data, 8'b0};
    assign z_fixed = {{4{z_data[11]}}, z_data, 8'b0};

    always @(posedge clk) begin

        filter_valid <= 0;

        if (data_valid) begin

            if (!initialized) begin

                avg_x <= x_fixed;
                avg_y <= y_fixed;
                avg_z <= z_fixed;

                initialized <= 1;

            end else begin

                // Low-pass estimation of gravity

                avg_x <= avg_x + ((x_fixed - avg_x) >>> 5);
                avg_y <= avg_y + ((y_fixed - avg_y) >>> 5);
                avg_z <= avg_z + ((z_fixed - avg_z) >>> 5);

                // Remove static acceleration

                x_filtered <= (x_fixed - avg_x) >>> 8;
                y_filtered <= (y_fixed - avg_y) >>> 8;
                z_filtered <= (z_fixed - avg_z) >>> 8;

                filter_valid <= 1;

            end
        end
    end

endmodule
